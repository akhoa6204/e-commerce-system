"""Tính danh sách người nhận cho từng nhóm. Chỉ khách đã đồng ý nhận tin, tài khoản còn hoạt động, email chưa bị chặn."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Max, Q
from django.utils import timezone

from .models import Segment, Suppression

PHONE_SLUGS = ("dien-thoai", "iphone", "dien-thoai-di-dong")


def base_users():
    User = get_user_model()
    return User.objects.filter(is_active=True, marketing_opt_in=True).exclude(email="").exclude(
        email__in=Suppression.objects.values("email"))


def segment_users(segment):
    from apps.orders.models import Order

    qs = base_users()
    now = timezone.now()
    done = Q(orders__status=Order.Status.DELIVERED)
    rule = segment.rule
    if rule == Segment.Rule.RECENT_BUYERS:
        qs = qs.filter(done, orders__created_at__gte=now - timedelta(days=segment.days))
    elif rule == Segment.Rule.BRAND_FANS and segment.brand_id:
        qs = qs.filter(done, orders__items__variant__option__product__brand=segment.brand_id)
    elif rule == Segment.Rule.CATEGORY_BUYERS and segment.category_id:
        qs = qs.filter(done, orders__items__variant__option__product__category=segment.category_id)
    elif rule == Segment.Rule.OLD_DEVICE:
        qs = qs.filter(done, orders__items__variant__option__product__category__slug__in=PHONE_SLUGS).annotate(last=Max("orders__created_at")).filter(last__lte=now - timedelta(days=segment.days))
    elif rule == Segment.Rule.CART:
        qs = qs.filter(cart__items__isnull=False)
    elif rule == Segment.Rule.NEVER_BOUGHT:
        qs = qs.exclude(orders__status=Order.Status.DELIVERED)
    return qs.distinct()


def campaign_users(campaign):
    """Hợp các nhóm của chiến dịch, không trùng."""
    ids = set()
    for seg in campaign.segments.all():
        ids.update(segment_users(seg).values_list("pk", flat=True))
    return get_user_model().objects.filter(pk__in=ids).order_by("pk")


def exclusion_counts():
    User = get_user_model()
    customers = User.objects.filter(is_staff=False, is_active=True)
    return {
        "not_opted": customers.filter(marketing_opt_in=False).count(),
        "suppressed": Suppression.objects.count(),
        "locked": User.objects.filter(is_staff=False, is_active=False).count(),
    }


DEFAULT_SEGMENTS = [
    ("Tất cả khách đăng ký nhận tin", "Đã tick đồng ý khi đăng ký hoặc ở trang Tài khoản", "subscribers", 90),
    ("Đã mua trong 90 ngày", "Khách có đơn Đã giao gần đây", "recent_buyers", 90),
    ("Mua điện thoại trên 18 tháng", "Gợi ý thu cũ đổi mới", "old_device", 540),
    ("Còn hàng trong giỏ", "Thêm vào giỏ nhưng chưa đặt", "cart", 90),
    ("Đăng ký nhưng chưa mua", "Gửi mã chào mừng, gợi ý sản phẩm bán chạy", "never_bought", 90),
]


def seed_segments(SegmentModel=Segment):
    for i, (name, desc, rule, days) in enumerate(DEFAULT_SEGMENTS):
        SegmentModel.objects.get_or_create(name=name, defaults={"description": desc, "rule": rule, "days": days, "order": i})
