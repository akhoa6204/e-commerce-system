"""Ghi lượt xem, thêm giỏ, câu tìm kiếm của khách để gợi ý. Không ghi nhân viên và bot."""
import re
from datetime import timedelta

from django.utils import timezone

from .models import ProductEvent, SearchTerm
from .query import clean

BOTS = re.compile(r"bot|crawl|spider|slurp|preview|facebookexternalhit|curl|wget|python-requests|headless", re.I)
REPEAT_AFTER = timedelta(minutes=30)  # xem lại trong khoảng này không tính thêm lượt
KEEP_DAYS = 180
TERM_KEEP_DAYS = 30
TERM_LENGTH = 60  # câu dài hơn không phải từ khoá phổ biến


def visitor_events(request):
    """Sự kiện của khách hiện tại: theo tài khoản, hoặc theo phiên nếu chưa đăng nhập."""
    if request.user.is_authenticated:
        return ProductEvent.objects.filter(user=request.user)
    key = request.session.session_key
    return ProductEvent.objects.filter(session_key=key, user__isnull=True) if key else ProductEvent.objects.none()


def _is_customer(request):
    agent = request.headers.get("User-Agent", "")
    return not (request.user.is_authenticated and request.user.is_staff) and bool(agent) and not BOTS.search(agent)


def record(request, product, kind):
    if not _is_customer(request):
        return
    if visitor_events(request).filter(product=product, kind=kind, created_at__gte=timezone.now() - REPEAT_AFTER).exists():
        return
    if request.user.is_authenticated:
        ProductEvent.objects.create(product=product, kind=kind, user=request.user)
        return
    if not request.session.session_key:
        request.session.create()
    ProductEvent.objects.create(product=product, kind=kind, session_key=request.session.session_key)


def record_search(request, q):
    text, key = " ".join(q.split()), clean(q)
    if not 2 <= len(key) <= TERM_LENGTH or len(text) > TERM_LENGTH or not _is_customer(request):
        return
    if not request.user.is_authenticated and not request.session.session_key:
        request.session.create()
    visitor = f"user:{request.user.pk}" if request.user.is_authenticated else request.session.session_key
    since = timezone.now() - timedelta(days=1)
    if not SearchTerm.objects.filter(key=key, visitor=visitor, created_at__gte=since).exists():
        SearchTerm.objects.create(text=text, key=key, visitor=visitor)


def delete_old():
    SearchTerm.objects.filter(created_at__lt=timezone.now() - timedelta(days=TERM_KEEP_DAYS)).delete()
    return ProductEvent.objects.filter(created_at__lt=timezone.now() - timedelta(days=KEEP_DAYS)).delete()[0]
