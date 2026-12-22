"""Ghi lượt xem, thêm giỏ của khách để gợi ý cá nhân hoá. Không ghi nhân viên và bot."""
import re
from datetime import timedelta

from django.utils import timezone

from .models import ProductEvent

BOTS = re.compile(r"bot|crawl|spider|slurp|preview|facebookexternalhit|curl|wget|python-requests|headless", re.I)
REPEAT_AFTER = timedelta(minutes=30)  # xem lại trong khoảng này không tính thêm lượt
KEEP_DAYS = 180


def visitor_events(request):
    """Sự kiện của khách hiện tại: theo tài khoản, hoặc theo phiên nếu chưa đăng nhập."""
    if request.user.is_authenticated:
        return ProductEvent.objects.filter(user=request.user)
    key = request.session.session_key
    return ProductEvent.objects.filter(session_key=key, user__isnull=True) if key else ProductEvent.objects.none()


def record(request, product, kind):
    agent = request.headers.get("User-Agent", "")
    if request.user.is_authenticated and request.user.is_staff or not agent or BOTS.search(agent):
        return
    if visitor_events(request).filter(product=product, kind=kind, created_at__gte=timezone.now() - REPEAT_AFTER).exists():
        return
    if request.user.is_authenticated:
        ProductEvent.objects.create(product=product, kind=kind, user=request.user)
        return
    if not request.session.session_key:
        request.session.create()
    ProductEvent.objects.create(product=product, kind=kind, session_key=request.session.session_key)


def delete_old():
    return ProductEvent.objects.filter(created_at__lt=timezone.now() - timedelta(days=KEEP_DAYS)).delete()[0]
