from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.catalog.models import OptionColor, Product
from apps.core.emails import absolute_url, send_email

from .models import Order, OrderAdjustment, OrderEvent, OrderItem


class OutOfStock(Exception):
    pass


def generate_code(prefix=None):
    prefix = prefix or settings.SEPAY["ORDER_PREFIX"]
    today = timezone.localdate()
    base = f"{prefix}-{today:%y%m%d}-"
    n = Order.objects.filter(code__startswith=base).count() + 1
    while Order.objects.filter(code=f"{base}{n:04d}").exists():
        n += 1
    return f"{base}{n:04d}"


@transaction.atomic
def place_order(*, lines, quote, user=None, created_by=None, channel=Order.Channel.ONLINE, **fields):
    """Tạo đơn từ danh sách (variant, qty) đã báo giá. Trừ tồn kho ngay, hoàn lại khi hủy."""
    variant_ids = [v.pk for v, _ in lines]
    locked = {v.pk: v for v in OptionColor.objects.select_for_update().select_related("option__product").filter(pk__in=variant_ids)}
    for v, qty in lines:
        current = locked[v.pk]
        if current.stock < qty and not current.option.product.allow_preorder:
            raise OutOfStock(f"{current.title} ({current.color}) chỉ còn {max(current.stock, 0)} sản phẩm.")

    order = Order.objects.create(
        code=generate_code(), user=user, created_by=created_by, channel=channel,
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
        OptionColor.objects.filter(pk=v.pk).update(stock=F("stock") - qty)
        Product.objects.filter(pk=v.option.product_id).update(sold_count=F("sold_count") + qty)
    for adj in quote.adjustments:
        OrderAdjustment.objects.create(order=order, label=adj["label"], amount=adj["amount"],
                                       kind=adj.get("kind", "discount"), ref=adj.get("ref", ""))
    OrderEvent.objects.create(order=order, message="Đơn hàng được tạo" + (" tại quầy" if channel == Order.Channel.POS else ""),
                              actor=created_by or user)
    try:
        from apps.promotions.services import record_usage

        transaction.on_commit(lambda: record_usage(order))
    except ImportError:
        pass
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
def change_status(order, status, actor=None, reason="", note=""):
    if order.status == status:
        return order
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
        for item in order.items.select_related("variant"):
            if item.variant_id:
                OptionColor.objects.filter(pk=item.variant_id).update(stock=F("stock") + item.quantity)
                Product.objects.filter(options__colors=item.variant_id).update(sold_count=F("sold_count") - item.quantity)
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
    if order.payment_status == Order.PaymentStatus.PAID:
        return order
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
