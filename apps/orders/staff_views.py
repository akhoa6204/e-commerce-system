"""Quản trị đơn hàng: danh sách, chi tiết, chuyển trạng thái, in phiếu, xuất Excel (CSV)."""
import csv
from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import services
from .models import Order, OrderEvent

STAFF_CANCEL_REASONS = [
    "Khách yêu cầu hủy qua điện thoại", "Không liên hệ được khách", "Hết hàng hoặc sai tồn kho",
    "Quá hạn chưa thanh toán chuyển khoản", "Nghi ngờ đơn ảo",
]
PAYMENT_FILTERS = [("", "Thanh toán: Tất cả"), ("cod", "COD"), ("bank", "Chuyển khoản"), ("cho-doi-soat", "Chuyển khoản chờ đối soát"),
                   ("cash", "Tiền mặt"), ("card", "Quẹt thẻ")]
VAT_FILTERS = [("", "Hóa đơn VAT: Tất cả"), ("co", "Có yêu cầu VAT"), ("chua", "VAT chưa xuất")]
CHANNEL_FILTERS = [("", "Kênh: Tất cả"), ("online", "Website"), ("pos", "Tại quầy")]

staff_required = staff_member_required(login_url="accounts:login")


def _parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def filtered_orders(params):
    qs = Order.objects.select_related("user").prefetch_related("items")
    q = params.get("q", "").strip()
    if q:
        qs = qs.filter(Q(code__icontains=q) | Q(full_name__icontains=q) | Q(phone__icontains=q.replace(" ", "")) | Q(email__icontains=q))
    tt = params.get("tt", "")
    if tt == "cho-doi-soat":
        qs = qs.filter(payment_method="bank", payment_status="unpaid").exclude(status="cancelled")
    elif tt:
        qs = qs.filter(payment_method=tt)
    vat = params.get("vat", "")
    if vat == "co":
        qs = qs.filter(need_invoice=True)
    elif vat == "chua":
        qs = qs.filter(need_invoice=True, invoice_issued_at__isnull=True).exclude(status="cancelled")
    if params.get("kenh"):
        qs = qs.filter(channel=params["kenh"])
    d1, d2 = _parse_date(params.get("tu")), _parse_date(params.get("den"))
    if d1:
        qs = qs.filter(created_at__date__gte=d1)
    if d2:
        qs = qs.filter(created_at__date__lte=d2)
    if params.get("tre"):
        qs = qs.filter(status="shipping", shipped_at__lt=timezone.now() - timedelta(days=3))
    return qs


@staff_required
def order_list(request):
    base = filtered_orders(request.GET)
    counts = dict(base.values_list("status").annotate(n=Count("id")))
    status = request.GET.get("status", "")
    tabs = [("", "Tất cả", sum(counts.values()))] + [(k, label, counts.get(k, 0)) for k, label in Order.Status.choices]
    qs = base.filter(status=status) if status else base
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    has_filters = any(request.GET.get(k) for k in ("q", "tt", "vat", "kenh", "tu", "den", "tre"))
    return render(request, "orders/staff/list.html", {
        "page": page, "tabs": tabs, "status": status, "params": request.GET, "has_filters": has_filters,
        "payment_filters": PAYMENT_FILTERS, "vat_filters": VAT_FILTERS, "channel_filters": CHANNEL_FILTERS,
    })


@staff_required
@require_POST
def bulk_action(request):
    codes = request.POST.getlist("codes")
    action = request.POST.get("action")
    if not codes:
        messages.info(request, "Chưa chọn đơn nào.")
        return redirect(request.POST.get("next") or "staff_orders:list")
    if action == "print":
        return redirect(f"/quan-tri/don-hang/in/?codes={','.join(codes)}")
    if action == "export":
        return export_csv(Order.objects.filter(code__in=codes))
    if action == "confirm":
        done = 0
        for order in Order.objects.filter(code__in=codes, status=Order.Status.PENDING):
            services.change_status(order, Order.Status.PROCESSING, actor=request.user)
            done += 1
        messages.success(request, f"Đã xác nhận {done} đơn.")
    return redirect(request.POST.get("next") or "staff_orders:list")


@staff_required
def export(request):
    return export_csv(filtered_orders(request.GET).filter(**({"status": request.GET["status"]} if request.GET.get("status") else {})))


def export_csv(qs):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="don-hang-{timezone.localdate():%Y%m%d}.csv"'
    response.write("﻿")  # BOM để Excel đọc đúng tiếng Việt
    w = csv.writer(response)
    w.writerow(["Mã đơn", "Ngày đặt", "Kênh", "Khách hàng", "SĐT", "Email", "Sản phẩm", "Tạm tính", "Giảm giá", "Phí ship",
                "Tổng tiền", "Thanh toán", "Trạng thái thanh toán", "Trạng thái", "Địa chỉ", "Hóa đơn VAT", "MST"])
    for o in qs.prefetch_related("items"):
        w.writerow([o.code, timezone.localtime(o.created_at).strftime("%d/%m/%Y %H:%M"), o.get_channel_display(), o.full_name, o.phone,
                    o.email, "; ".join(f"{i.product_name} ({i.variant_label}) x{i.quantity}" for i in o.items.all()),
                    int(o.subtotal), int(o.discount_total), int(o.shipping_fee), int(o.total), o.payment_short,
                    o.get_payment_status_display(), o.get_status_display(), o.address or o.store,
                    o.invoice_name if o.need_invoice else "", o.invoice_tax_code])
    return response


def _customer_summary(order):
    if not order.user_id:
        return None
    prev = Order.objects.filter(user=order.user_id).exclude(pk=order.pk).exclude(status="cancelled")
    agg = prev.aggregate(n=Count("id"), total=Sum("total"))
    return {"orders": agg["n"], "spent": agg["total"] or 0}


@staff_required
def order_detail(request, code):
    order = get_object_or_404(Order.objects.select_related("user", "created_by", "cancelled_by"), code=code)
    return render(request, "orders/staff/detail.html", {
        "order": order, "events": order.events.select_related("actor").order_by("-created_at"),
        "customer": _customer_summary(order), "reasons": STAFF_CANCEL_REASONS,
        "carriers": ["Giao Hàng Nhanh", "Giao Hàng Tiết Kiệm", "Viettel Post", "J&T Express", "Nhân viên cửa hàng"],
    })


@staff_required
@require_POST
def order_action(request, code):
    order = get_object_or_404(Order, code=code)
    action = request.POST.get("action")
    try:
        if action == "advance" and order.next_status:
            if order.next_status[0] == "shipping" and request.POST.get("tracking_code"):
                order.carrier = request.POST.get("carrier", "")[:60]
                order.tracking_code = request.POST.get("tracking_code", "")[:60]
                order.save(update_fields=["carrier", "tracking_code"])
            services.change_status(order, order.next_status[0], actor=request.user)
            messages.success(request, f"Đơn {order.code}: {order.get_status_display()}.")
        elif action == "cancel":
            reason = request.POST.get("reason", "")
            if reason == "other":
                reason = request.POST.get("other", "").strip() or "Lý do khác"
            if not reason:
                messages.error(request, "Vui lòng chọn lý do hủy.")
                return redirect("staff_orders:detail", code=code)
            services.change_status(order, Order.Status.CANCELLED, actor=request.user, reason=reason)
            if request.POST.get("notify") and order.email:
                services.send_order_email(order, cancelled=True)
            messages.success(request, f"Đã hủy đơn {order.code}.")
        elif action == "mark_paid":
            services.mark_paid(order, note="Nhân viên xác nhận đã nhận tiền", actor=request.user)
            messages.success(request, "Đã ghi nhận thanh toán.")
        elif action == "invoice":
            order.invoice_issued_at = timezone.now()
            order.save(update_fields=["invoice_issued_at"])
            OrderEvent.objects.create(order=order, message="Đã xuất hóa đơn VAT", actor=request.user, is_internal=True)
        elif action == "shipping":
            order.carrier = request.POST.get("carrier", "")[:60]
            order.tracking_code = request.POST.get("tracking_code", "")[:60]
            order.save(update_fields=["carrier", "tracking_code"])
            OrderEvent.objects.create(order=order, message=f"Cập nhật vận đơn: {order.carrier} {order.tracking_code}", actor=request.user)
        elif action == "note" and request.POST.get("note", "").strip():
            OrderEvent.objects.create(order=order, message=request.POST["note"].strip()[:500], actor=request.user, is_internal=True)
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("staff_orders:detail", code=code)


@staff_required
def print_slips(request):
    codes = [c for c in request.GET.get("codes", "").split(",") if c]
    orders = Order.objects.filter(code__in=codes).prefetch_related("items", "adjustments")
    return render(request, "orders/staff/print.html", {"orders": orders, "receipt": request.GET.get("loai") == "hoa-don"})
