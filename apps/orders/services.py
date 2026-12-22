from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.catalog.models import OptionColor, Product
from apps.core.emails import absolute_url, send_email

from .models import Order, OrderAdjustment, OrderEvent, OrderItem


class OrderError(Exception):
    """Lỗi nghiệp vụ khi tạo đơn: báo cho người dùng, không phải lỗi hệ thống."""


class OutOfStock(OrderError):
    pass


class PromotionUnavailable(OrderError):
    pass


def lock_order(order):
    """Khóa dòng đơn trong transaction hiện tại và nạp lại trạng thái mới nhất từ DB.

    Mọi thao tác đổi trạng thái/thanh toán đi qua đây để hai request đồng thời
    (khách hủy + nhân viên xác nhận, webhook + lệnh hủy quá hạn...) chạy lần lượt.

    Thứ tự khóa chung của dự án để không bị deadlock: đơn, biến thể (theo id), sản phẩm (theo id), khuyến mãi (theo id).
    Dùng no_key=True để không chặn các bản ghi khác đang trỏ khóa ngoại tới dòng này."""
    Order.objects.select_for_update(no_key=True).filter(pk=order.pk).exists()
    order.refresh_from_db()
    return order


def _move_stock(moves):
    """moves: [(variant_id, product_id, số lượng bán ra)], số âm là hoàn lại. Cập nhật theo id tăng dần để tránh deadlock."""
    by_variant, by_product = Counter(), Counter()
    for variant_id, product_id, qty in moves:
        by_variant[variant_id] += qty
        by_product[product_id] += qty
    for pk, qty in sorted(by_variant.items()):
        OptionColor.objects.filter(pk=pk).update(stock=F("stock") - qty)
    for pk, qty in sorted(by_product.items()):
        Product.objects.filter(pk=pk).update(sold_count=F("sold_count") + qty)


@transaction.atomic
def place_order(*, lines, quote, user=None, created_by=None, channel=Order.Channel.ONLINE, **fields):
    """Tạo đơn từ danh sách (variant, qty) đã báo giá. Trừ tồn kho ngay, hoàn lại khi hủy."""
    variant_ids = [v.pk for v, _ in lines]
    locked = {v.pk: v for v in OptionColor.objects.select_for_update(of=("self",), no_key=True)
              .select_related("option__product").filter(pk__in=variant_ids).order_by("pk")}
    for v, qty in lines:
        current = locked[v.pk]
        if current.stock < qty and not current.option.product.allow_preorder:
            raise OutOfStock(f"{current.title} ({current.color}) chỉ còn {max(current.stock, 0)} sản phẩm.")

    order = Order.objects.create(
        user=user, created_by=created_by, channel=channel,
        subtotal=quote.subtotal, discount_total=quote.discount_total, shipping_fee=quote.shipping_fee,
        total=quote.total, coupon_code=quote.coupon_code, **fields,
    )
    if order.payment_method == Order.Payment.BANK and channel == Order.Channel.ONLINE:
        order.payment_due_at = order.created_at + timedelta(minutes=settings.SEPAY["PAYMENT_TIMEOUT_MINUTES"])
        order.save(update_fields=["payment_due_at"])
    for v, qty in lines:
        img = v.image
        OrderItem.objects.create(
            order=order, variant=v, product_name=v.option.product.name, variant_label=v.variant_label,
            sku=v.sku, image_url=img.url if img else "", unit_price=v.price, compare_price=v.compare_price, quantity=qty)
    _move_stock([(v.pk, v.option.product_id, qty) for v, qty in lines])
    for adj in quote.adjustments:
        OrderAdjustment.objects.create(order=order, label=adj["label"], amount=adj["amount"],
                                       kind=adj.get("kind", "discount"), ref=adj.get("ref", ""))
    OrderEvent.objects.create(order=order, message="Đơn hàng được tạo" + (" tại quầy" if channel == Order.Channel.POS else ""),
                              actor=created_by or user)
    from apps.promotions.services import record_usage

    # Ghi lượt dùng ngay trong transaction: hết lượt thì cả đơn bị hủy, tồn kho không bị trừ.
    record_usage(order)
    if order.email:
        transaction.on_commit(lambda: send_order_email(order))
    return order


STATUS_FIELDS = {
    Order.Status.PROCESSING: "confirmed_at",
    Order.Status.SHIPPING: "shipped_at",
    Order.Status.DELIVERED: "delivered_at",
    Order.Status.CANCELLED: "cancelled_at",
}


@transaction.atomic
def change_status(order, status, actor=None, reason="", note="", only_from=None):
    """only_from: các trạng thái được phép chuyển đi, kiểm tra lại sau khi khóa (vd khách chỉ hủy được khi chưa giao)."""
    lock_order(order)
    if order.status == status:
        return order
    if only_from is not None and order.status not in only_from:
        raise ValueError(f"Đơn đang ở trạng thái \"{order.get_status_display()}\", không thể thực hiện thao tác này.")
    if order.status == Order.Status.CANCELLED:
        raise ValueError("Đơn đã hủy không thể đổi trạng thái.")
    now = timezone.now()
    order.status = status
    if status in STATUS_FIELDS:
        setattr(order, STATUS_FIELDS[status], now)
    if status in (Order.Status.SHIPPING, Order.Status.DELIVERED) and not order.confirmed_at:
        order.confirmed_at = now
    if status == Order.Status.DELIVERED and not order.shipped_at:
        order.shipped_at = now
    if status == Order.Status.DELIVERED and order.payment_method in (Order.Payment.COD, Order.Payment.CASH, Order.Payment.CARD):
        order.payment_status = Order.PaymentStatus.PAID
        order.paid_at = order.paid_at or now
    if status == Order.Status.CANCELLED:
        order.cancel_reason = reason
        order.cancelled_by = actor
        _move_stock([(i.variant_id, i.variant.option.product_id, -i.quantity)
                     for i in order.items.select_related("variant__option") if i.variant_id])
        if order.payment_status == Order.PaymentStatus.PAID:
            order.payment_status = Order.PaymentStatus.REFUNDED
    order.save()
    msg = f"Chuyển trạng thái: {order.get_status_display()}"
    if reason:
        msg += f" · Lý do: {reason}"
    OrderEvent.objects.create(order=order, message=msg, actor=actor)
    if note:
        OrderEvent.objects.create(order=order, message=note, actor=actor, is_internal=True)
    return order


@transaction.atomic
def mark_paid(order, note="", actor=None):
    lock_order(order)
    if order.payment_status == Order.PaymentStatus.PAID:
        return order
    if order.status == Order.Status.CANCELLED:
        raise ValueError("Đơn đã hủy, không thể xác nhận thanh toán.")
    order.payment_status = Order.PaymentStatus.PAID
    order.paid_at = timezone.now()
    order.save(update_fields=["payment_status", "paid_at", "updated_at"])
    OrderEvent.objects.create(order=order, message=note or "Đã nhận thanh toán", actor=actor)
    if order.status == Order.Status.PENDING:
        change_status(order, Order.Status.PROCESSING, actor=actor)
    if order.email:
        transaction.on_commit(lambda: send_order_email(order, paid=True))
    return order


def cancel_expired_transfers():
    """Hủy các đơn chuyển khoản quá hạn chưa thanh toán. Chạy định kỳ (cron) hoặc khi mở trang."""
    expired = Order.objects.filter(payment_method=Order.Payment.BANK, payment_status=Order.PaymentStatus.UNPAID,
                                   status=Order.Status.PENDING, payment_due_at__lt=timezone.now())
    n = 0
    for order in expired:
        with transaction.atomic():
            lock_order(order)
            # Webhook có thể vừa ghi nhận thanh toán trong lúc đang quét: kiểm tra lại sau khi khóa.
            if order.payment_status != Order.PaymentStatus.UNPAID or order.status != Order.Status.PENDING:
                continue
            change_status(order, Order.Status.CANCELLED, reason="Quá hạn chuyển khoản")
            n += 1
    return n


def mask_phone(phone):
    return f"{phone[:4]} ••• {phone[-3:]}" if len(phone) >= 7 else phone


def send_order_email(order, paid=False, cancelled=False):
    from apps.payments.sepay import bank_info

    subject = (f"Đơn hàng {order.code} đã bị hủy" if cancelled else
               f"Đã nhận thanh toán đơn {order.code}" if paid else f"Đơn hàng {order.code} đã được ghi nhận")
    send_email(order.email, subject, "order_confirmation", {
        "order": order, "items": order.items.all(), "adjustments": order.adjustments.all(), "paid": paid, "cancelled": cancelled,
        "bank": bank_info(), "masked_phone": mask_phone(order.phone),
        "order_url": absolute_url(order.get_absolute_url()),
        "first_name": order.full_name.split()[-1] if order.full_name else "",
    })
