from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import Address, InvoiceProfile
from apps.cart import services as cart_services
from apps.payments.sepay import bank_info, qr_url

from . import services
from .forms import CANCEL_REASONS, CancelOrderForm, CheckoutForm
from .models import Order
from .pricing import quote


def _checkout_lines(request):
    cart = cart_services.get_cart(request)
    items = cart_services.cart_items(cart)
    summary = cart_services.summarize(items)
    return cart, summary["rows"]


@login_required
def checkout(request):
    cart, rows = _checkout_lines(request)
    if not rows:
        messages.info(request, "Chọn ít nhất một sản phẩm để thanh toán.")
        return redirect("cart:detail")
    user = request.user
    addresses = list(user.addresses.all())
    default_addr = next((a for a in addresses if a.is_default), addresses[0] if addresses else None)
    invoice = user.invoice_profiles.first()
    initial = {
        "full_name": user.full_name, "phone": user.phone, "email": user.email,
        "address_id": default_addr.pk if default_addr else "",
        "invoice_name": invoice.company_name if invoice else "", "invoice_tax_code": invoice.tax_code if invoice else "",
        "invoice_address": invoice.address if invoice else "", "invoice_email": invoice.email if invoice else user.email,
    }
    form = CheckoutForm(request.POST or None, user=user, initial=initial)
    lines = [(i.variant, i.quantity) for i in rows]
    data = form.data if form.is_bound else initial
    q = quote(lines, user=user, coupon_code=request.session.get("coupon", ""),
              fulfillment=data.get("fulfillment", "delivery"), speed=data.get("speed", "standard"))
    form.order_total = q.total

    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        q = quote(lines, user=user, coupon_code=request.session.get("coupon", ""), fulfillment=d["fulfillment"], speed=d["speed"])
        address, province = form.address_text()
        try:
            order = services.place_order(
                lines=lines, quote=q, user=user,
                full_name=d["full_name"], phone=d["phone"], email=d["email"] or user.email,
                fulfillment=d["fulfillment"], speed=d["speed"] if d["fulfillment"] == "delivery" else "standard",
                address=address, province=province, store=d["store"] if d["fulfillment"] == "pickup" else "",
                note=d["note"], payment_method=d["payment_method"],
                need_invoice=d["need_invoice"], invoice_type=d["invoice_type"] if d["need_invoice"] else "",
                invoice_name=d["invoice_name"] if d["need_invoice"] else "",
                invoice_tax_code=d["invoice_tax_code"] if d["need_invoice"] else "",
                invoice_address=d["invoice_address"] if d["need_invoice"] else "",
                invoice_email=d["invoice_email"] if d["need_invoice"] else "",
            )
        except services.OrderError as e:
            messages.error(request, str(e))
            return redirect("cart:detail")
        if d["fulfillment"] == "delivery" and not d.get("address_id") and d.get("save_address"):
            Address.objects.create(user=user, full_name=d["full_name"], phone=d["phone"], street=d["street"],
                                   ward=d["ward"], district=d["district"], province=d["province"])
        if d["need_invoice"] and d["invoice_type"] == "company":
            InvoiceProfile.objects.update_or_create(user=user, tax_code=d["invoice_tax_code"], defaults={
                "company_name": d["invoice_name"], "email": d["invoice_email"], "address": d["invoice_address"],
                "last_used_at": timezone.now()})
        cart_services.clear_items(cart, [v.pk for v, _ in lines])
        request.session.pop("coupon", None)
        return redirect("orders:placed", code=order.code)

    return render(request, "orders/checkout.html", {
        "form": form, "rows": rows, "quote": q, "addresses": addresses,
        "stores": request_stores(), "bank": bank_info(),
    })


def request_stores():
    from django.conf import settings

    return settings.STORE["pickup_stores"]


def _own_order(request, code):
    order = get_object_or_404(Order.objects.prefetch_related("items", "adjustments"), code=code)
    if not request.user.is_authenticated or (order.user_id != request.user.pk and not request.user.is_staff):
        raise Http404
    return order


@login_required
def placed(request, code):
    """Trang đặt hàng thành công; với chuyển khoản hiển thị mã QR SePay và đếm ngược."""
    services.cancel_expired_transfers()
    order = _own_order(request, code)
    return render(request, "orders/placed.html", {"order": order, "qr_url": qr_url(order), "bank": bank_info()})


@login_required
def payment_status(request, code):
    """htmx hỏi lại mỗi vài giây trên trang QR: khi đã nhận tiền thì tải lại trang."""
    order = _own_order(request, code)
    if order.payment_status == Order.PaymentStatus.PAID or order.status == Order.Status.CANCELLED:
        response = HttpResponse("")
        response["HX-Refresh"] = "true"
        return response
    return HttpResponse(status=204)


STATUS_TABS = [("", "Tất cả")] + [(s.value, s.label) for s in Order.Status]


@login_required
def my_orders(request):
    services.cancel_expired_transfers()
    qs = request.user.orders.prefetch_related("items").order_by("-created_at")
    counts = dict(qs.order_by().values_list("status").annotate(n=Count("id")))
    status = request.GET.get("status", "")
    if status:
        qs = qs.filter(status=status)
    term = (request.GET.get("q") or "").strip()
    if term:
        qs = qs.filter(Q(code__icontains=term) | Q(items__product_name__icontains=term)).distinct()
    page = Paginator(qs, 10).get_page(request.GET.get("page"))
    tabs = [(k, label, sum(counts.values()) if not k else counts.get(k, 0)) for k, label in STATUS_TABS]
    return render(request, "orders/my_orders.html", {"page_obj": page, "orders": page.object_list, "tabs": tabs,
                                                     "status": status, "q": term})


@login_required
def order_detail(request, code):
    services.cancel_expired_transfers()
    order = _own_order(request, code)
    return render(request, "orders/order_detail.html", {
        "order": order, "cancel_form": CancelOrderForm(), "reasons": CANCEL_REASONS,
        "events": order.events.filter(is_internal=False)[:10],
    })


@login_required
@require_POST
def cancel(request, code):
    order = _own_order(request, code)
    form = CancelOrderForm(request.POST)
    if not order.can_cancel or order.status == Order.Status.SHIPPING:
        messages.error(request, "Đơn đã được giao cho đơn vị vận chuyển nên không thể hủy.")
    elif form.is_valid():
        try:
            services.change_status(order, Order.Status.CANCELLED, actor=request.user, reason=form.reason_text(),
                                   only_from=(Order.Status.PENDING, Order.Status.PROCESSING))
            messages.success(request, f"Đã hủy đơn {order.code}.")
        except ValueError as e:
            messages.error(request, str(e))
    else:
        messages.error(request, "Vui lòng chọn lý do hủy.")
    return redirect("orders:detail", code=order.code)


@login_required
@require_POST
def reorder(request, code):
    order = _own_order(request, code)
    added = 0
    for item in order.items.select_related("variant__option__product"):
        v = item.variant
        if v and v.is_active and (v.stock > 0 or v.option.product.allow_preorder):
            cart_services.add(request, v, item.quantity)
            added += 1
    if added:
        messages.success(request, f"Đã thêm {added} sản phẩm vào giỏ hàng.")
    else:
        messages.error(request, "Các sản phẩm trong đơn hiện đã hết hàng.")
    return redirect("cart:detail")
