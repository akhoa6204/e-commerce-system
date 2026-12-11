from django.apps import apps


def badge_counts():
    """Đếm việc cần xử lý: đơn chờ xác nhận, phiếu thu cũ chờ, đánh giá chưa phản hồi."""
    counts = {}
    if apps.is_installed("apps.orders"):
        from apps.orders.models import Order

        counts["orders"] = Order.objects.filter(status=Order.Status.PENDING).count() or ""
    if apps.is_installed("apps.tradein"):
        from apps.tradein.models import TradeIn

        counts["tradeins"] = TradeIn.objects.filter(status=TradeIn.Status.PENDING).count() or ""
    if apps.is_installed("apps.reviews"):
        from apps.reviews.models import Review

        counts["reviews"] = Review.objects.filter(reply__isnull=True).count() or ""
    return counts
