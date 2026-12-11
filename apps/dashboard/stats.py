"""Số liệu trang Tổng quan."""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, F, Min, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.catalog.models import OptionColor
from apps.orders.models import Order, OrderItem

LOW_STOCK = 3
PERIODS = [("7", "7 ngày"), ("14", "14 ngày"), ("30", "30 ngày"), ("thang", "Tháng này")]


def revenue_q():
    """Doanh thu tính trên đơn đã thanh toán hoặc đã giao, không tính đơn hủy."""
    return ~Q(status=Order.Status.CANCELLED) & (Q(payment_status=Order.PaymentStatus.PAID) | Q(status=Order.Status.DELIVERED))


def _day_range(day):
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(timezone.datetime.combine(day, timezone.datetime.min.time()), tz)
    return start, start + timedelta(days=1)


def today_stats():
    today = timezone.localdate()
    t0, t1 = _day_range(today)
    y0, _ = _day_range(today - timedelta(days=1))
    rev_today = Order.objects.filter(revenue_q(), created_at__gte=t0, created_at__lt=t1).aggregate(s=Sum("total"))["s"] or 0
    rev_yday = Order.objects.filter(revenue_q(), created_at__gte=y0, created_at__lt=t0).aggregate(s=Sum("total"))["s"] or 0
    new = Order.objects.filter(created_at__gte=t0, created_at__lt=t1)
    pending = Order.objects.filter(status=Order.Status.PENDING)
    oldest = pending.aggregate(m=Min("created_at"))["m"]
    delta = round((rev_today - rev_yday) * 100 / rev_yday) if rev_yday else None
    return {
        "revenue": rev_today, "revenue_delta": delta,
        "new_orders": new.count(), "new_paid": new.filter(payment_status=Order.PaymentStatus.PAID).count(),
        "pending": pending.count(), "pending_oldest": oldest,
        "low_stock": low_stock_qs().count(),
    }


def low_stock_qs():
    return (OptionColor.objects.filter(is_active=True, option__is_active=True, option__product__is_active=True, stock__lt=LOW_STOCK)
            .select_related("option__product").order_by("stock"))


def revenue_series(period="14"):
    today = timezone.localdate()
    if period == "thang":
        start = today.replace(day=1)
    else:
        start = today - timedelta(days=int(period) - 1)
    t0, _ = _day_range(start)
    rows = (Order.objects.filter(revenue_q(), created_at__gte=t0).annotate(day=TruncDate("created_at"))
            .values("day").annotate(total=Sum("total")).order_by("day"))
    by_day = {r["day"]: r["total"] for r in rows}
    days = [start + timedelta(days=i) for i in range((today - start).days + 1)]
    series = [{"day": d, "total": by_day.get(d, Decimal(0))} for d in days]
    peak = max((s["total"] for s in series), default=0)
    # Trục y: 4 nấc tròn triệu
    step = _nice_step(peak / 4 if peak else 1_000_000)
    top = step * 4
    for s in series:
        s["pct"] = float(s["total"] / top * 100) if top else 0
    ticks = [step * i for i in range(5)]
    label_every = max(1, len(series) // 7)
    for i, s in enumerate(series):
        s["show_label"] = (len(series) - 1 - i) % label_every == 0
    return {"series": series, "ticks": ticks, "total": sum(s["total"] for s in series), "days": len(series)}


def _nice_step(raw):
    raw = max(Decimal(raw), Decimal(1))
    magnitude = Decimal(10) ** (len(str(int(raw))) - 1)
    for m in (1, 2, 2.5, 5, 10):
        if raw <= magnitude * Decimal(str(m)):
            return magnitude * Decimal(str(m))
    return magnitude * 10


def todo_counts():
    now = timezone.now()
    counts = [
        ("Đơn chờ xác nhận", Order.objects.filter(status=Order.Status.PENDING).count(), "/quan-tri/don-hang/?status=pending"),
        ("Chuyển khoản chờ đối soát", Order.objects.filter(payment_method=Order.Payment.BANK, payment_status=Order.PaymentStatus.UNPAID)
         .exclude(status=Order.Status.CANCELLED).count(), "/quan-tri/don-hang/?tt=cho-doi-soat"),
        ("Đơn đang giao quá 3 ngày", Order.objects.filter(status=Order.Status.SHIPPING, shipped_at__lt=now - timedelta(days=3)).count(),
         "/quan-tri/don-hang/?status=shipping&tre=1"),
    ]
    try:
        from apps.reviews.models import Review

        counts.append(("Đánh giá chưa trả lời", Review.objects.filter(reply="").count(), "/quan-tri/danh-gia/?tl=chua"))
    except ImportError:
        pass
    counts += [
        ("Hóa đơn VAT chưa xuất", Order.objects.filter(need_invoice=True, invoice_issued_at__isnull=True)
         .exclude(status=Order.Status.CANCELLED).count(), "/quan-tri/don-hang/?vat=chua"),
        ("Phiên bản sắp hết hàng", low_stock_qs().count(), "/quan-tri/san-pham/?ton=sap-het"),
    ]
    return counts


def best_sellers(days=14, limit=5):
    since = timezone.now() - timedelta(days=days)
    return list(OrderItem.objects.filter(order__created_at__gte=since).exclude(order__status=Order.Status.CANCELLED)
                .exclude(variant__isnull=True)
                .values("variant__option__product__name", "variant__option__product__slug", "variant__option__product__category__slug")
                .annotate(qty=Sum("quantity"), revenue=Sum(F("unit_price") * F("quantity")))
                .order_by("-revenue")[:limit])
