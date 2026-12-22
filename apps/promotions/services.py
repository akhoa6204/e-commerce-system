"""Khuyến mãi: tính giảm giá cho giỏ/đơn, chọn chương trình cho từng vị trí hiển thị."""
from dataclasses import dataclass
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Prefetch, Q

from apps.core.utils import format_vnd

from .models import Promotion, PromotionPlacement, PromotionUsage, SavedCoupon

HERO_MAX = 5
STRIP_MAX = 4
CATEGORY_MAX = 3
PRODUCT_PERKS_MAX = 4


# ---------- Phạm vi áp dụng ----------

def _scope(promo, bundle=False):
    """Tập id danh mục, hãng, sản phẩm áp dụng. Rỗng hết nghĩa là mọi sản phẩm."""
    if bundle:
        return {"categories": {c.pk for c in promo.bundle_categories.all()}, "brands": set(),
                "products": {p.pk for p in promo.bundle_products.all()}}
    return {"categories": {c.pk for c in promo.categories.all()}, "brands": {b.pk for b in promo.brands.all()},
            "products": {p.pk for p in promo.products.all()}}


def _matches(scope, product):
    if not any(scope.values()):
        return True
    return (product.pk in scope["products"] or product.category_id in scope["categories"]
            or product.brand_id in scope["brands"])


def applies_to_product(promo, product):
    return _matches(_scope(promo), product)


def _prefetched(qs):
    return qs.prefetch_related("categories", "brands", "products", "bundle_categories", "bundle_products")


# ---------- Điều kiện khách hàng ----------

def _audience_ok(promo, user):
    if promo.audience == Promotion.Audience.ALL:
        return True
    if promo.audience == Promotion.Audience.STUDENT:
        return False  # Xác minh tại cửa hàng, không tự giảm online
    if not (user and user.is_authenticated):
        return False
    if promo.audience == Promotion.Audience.FIRST_ORDER:
        return not user.orders.exclude(status="cancelled").exists()
    return True


def _user_limit_ok(promo, user):
    if not promo.per_user_limit:
        return True
    if not (user and user.is_authenticated):
        return False
    return PromotionUsage.objects.filter(promotion=promo, user=user).count() < promo.per_user_limit


# ---------- Tính tiền ----------

def _discount_on(promo, base):
    if base <= 0:
        return Decimal(0)
    if promo.discount_type == Promotion.DiscountType.PERCENT:
        amount = (base * promo.discount_value / 100 / 1000).quantize(Decimal(1)) * 1000  # làm tròn nghìn đồng
        if promo.max_discount:
            amount = min(amount, promo.max_discount)
    else:
        amount = promo.discount_value
    return min(Decimal(amount), base)


def evaluate(promo, lines, user=None):
    """Trả về (số tiền giảm, lý do không đạt). lines = [(variant, qty)]."""
    if not _audience_ok(promo, user):
        return Decimal(0), "Mã không áp dụng cho tài khoản của bạn."
    scope = _scope(promo)
    eligible = sum((v.price * q for v, q in lines if _matches(scope, v.option.product)), Decimal(0))
    if not eligible:
        return Decimal(0), "Giỏ hàng chưa có sản phẩm áp dụng mã này."
    if promo.per_user_limit and not (user and user.is_authenticated):
        return Decimal(0), "Vui lòng đăng nhập để dùng ưu đãi này."
    if not _user_limit_ok(promo, user):
        return Decimal(0), "Bạn đã dùng hết lượt của ưu đãi này."
    if promo.kind == Promotion.Kind.BUNDLE:
        bundle_scope = _scope(promo, bundle=True)
        extra = sum((v.price * q for v, q in lines if _matches(bundle_scope, v.option.product)), Decimal(0))
        if not extra:
            return Decimal(0), "Cần mua kèm sản phẩm trong chương trình."
        return _discount_on(promo, extra if promo.discount_type == Promotion.DiscountType.PERCENT else eligible + extra), ""
    if eligible < promo.min_order_value:
        return Decimal(0), f"Cần mua thêm {format_vnd(promo.min_order_value - eligible)} để dùng mã."
    return _discount_on(promo, eligible), ""


def _adjustment(promo, amount, kind):
    label = f"Mã {promo.code}" if kind == "coupon" else promo.title
    return {"label": label, "amount": -amount, "kind": kind, "ref": str(promo.pk)}


def apply_promotions(q, user=None, coupon_code=""):
    """Thêm các dòng giảm giá vào Quote: ưu đãi tự động (có thể cộng dồn) và tối đa một mã giảm giá."""
    lines = q.lines
    autos = _prefetched(Promotion.objects.running().filter(kind__in=[Promotion.Kind.AUTO, Promotion.Kind.BUNDLE]))
    found = [(p, evaluate(p, lines, user)[0]) for p in autos]
    found = [(p, a) for p, a in found if a > 0]
    stack = [(p, a) for p, a in found if p.stackable]
    solo = max((x for x in found if not x[0].stackable), key=lambda x: x[1], default=None)
    chosen = [solo] if solo and solo[1] > sum(a for _, a in stack) else stack
    q.adjustments.extend(_adjustment(p, a, "promotion") for p, a in chosen)

    if coupon_code:
        promo = _prefetched(Promotion.objects.running().filter(kind=Promotion.Kind.COUPON, code__iexact=coupon_code)).first()
        if not promo:
            q.coupon_error = "Mã giảm giá không tồn tại hoặc đã hết hạn."
            return q
        remaining = q.subtotal - q.discount_total
        amount, reason = evaluate(promo, lines, user)
        amount = min(amount, remaining)
        if amount <= 0:
            q.coupon_error = reason or "Mã không áp dụng cho giỏ hàng này."
            return q
        q.coupon_code = promo.code
        q.adjustments.append(_adjustment(promo, amount, "coupon"))
    return q


def cart_hint(q, user=None):
    """Gợi ý ở giỏ hàng: chương trình gần đạt giá trị tối thiểu."""
    applied = {a["ref"] for a in q.adjustments}
    promos = _prefetched(Promotion.objects.running().filter(placements__slot="cart", placements__is_active=True).distinct())
    for promo in promos:
        if str(promo.pk) in applied or not promo.min_order_value:
            continue
        scope = _scope(promo)
        eligible = sum((v.price * n for v, n in q.lines if _matches(scope, v.option.product)), Decimal(0))
        if 0 < eligible < promo.min_order_value:
            need = promo.min_order_value - eligible
            how = f"nhập mã {promo.code}" if promo.code else "tự động áp dụng"
            return f"Mua thêm {format_vnd(need)} để được {promo.discount_text.lower()} ({how})."
    return ""


@transaction.atomic
def record_usage(order):
    """Ghi nhận lượt dùng khi tạo đơn, trong cùng transaction với đơn.

    Khóa dòng khuyến mãi rồi kiểm tra lại giới hạn tổng và giới hạn mỗi khách, vì giá
    được tính trước đó mà không khóa: hai khách cùng dùng lượt cuối thì chỉ một đơn được tạo."""
    from apps.orders.services import PromotionUnavailable

    used = order.adjustments.filter(kind__in=["promotion", "coupon"]).exclude(ref="")
    for adj in sorted(used, key=lambda a: int(a.ref)):  # khóa theo id tăng dần để tránh deadlock
        promo = Promotion.objects.select_for_update(no_key=True).filter(pk=adj.ref).first()
        if not promo:
            continue
        if PromotionUsage.objects.filter(promotion=promo, order=order).exists():
            continue
        name = f"Mã {promo.code}" if promo.code else f"Ưu đãi \"{promo.title}\""
        if promo.per_user_limit and order.user_id and (
                PromotionUsage.objects.filter(promotion=promo, user_id=order.user_id).count() >= promo.per_user_limit):
            raise PromotionUnavailable(f"{name} bạn đã dùng hết lượt. Vui lòng tải lại giỏ hàng.")
        bumped = Promotion.objects.filter(pk=promo.pk).filter(
            Q(usage_limit__isnull=True) | Q(used_count__lt=F("usage_limit"))).update(used_count=F("used_count") + 1)
        if not bumped:
            raise PromotionUnavailable(f"{name} vừa hết lượt sử dụng. Vui lòng tải lại giỏ hàng.")
        PromotionUsage.objects.create(promotion=promo, order=order, user=order.user, amount=-adj.amount)


# ---------- Vị trí hiển thị ----------

def _placed(slot, category=None):
    qs = (PromotionPlacement.objects.filter(slot=slot, is_active=True, promotion__in=Promotion.objects.running())
          .select_related("promotion").order_by("priority", "id"))
    if category is not None:
        qs = qs.filter(category=category)
    return qs


def home_placements():
    hero = [p.promotion for p in _placed("home_hero")[:HERO_MAX]]
    strip_all = [p.promotion for p in _placed("home_strip")]
    return {"home_hero": hero, "home_strip": strip_all[:STRIP_MAX], "home_strip_more": max(len(strip_all) - STRIP_MAX, 0)}


def category_banners(category):
    """Banner chèn giữa lưới sản phẩm: {vị trí sau sản phẩm thứ n: khuyến mãi}."""
    banners = [p.promotion for p in _placed("category", category)[:CATEGORY_MAX]]
    return dict(zip([6, 15, 24], banners))  # Sau hàng 2, 5, 8 với lưới 3 cột


def product_perks(product, user=None):
    """Các ưu đãi áp dụng cho sản phẩm, xếp theo cách áp dụng: tự động, mã, theo đối tượng/tại cửa hàng."""
    promos = _prefetched(Promotion.objects.running().filter(placements__slot="product", placements__is_active=True).distinct())
    order = {"auto": 0, "bundle": 0, "coupon": 1, "info": 2}
    perks = [p for p in promos if applies_to_product(p, product)]
    perks.sort(key=lambda p: order[p.kind])
    saved = set(SavedCoupon.objects.filter(user=user).values_list("promotion_id", flat=True)) if user and user.is_authenticated else set()
    for p in perks:
        p.saved = p.pk in saved
    return perks


def welcome_coupon():
    return Promotion.objects.running().filter(kind=Promotion.Kind.COUPON, is_welcome=True).exclude(code=None).first()


def page_promotions():
    """Chương trình đang chạy và sắp diễn ra cho trang /khuyen-mai/."""
    running = list(_prefetched(Promotion.objects.running()).prefetch_related(
        Prefetch("placements", queryset=PromotionPlacement.objects.filter(slot="promo_page"), to_attr="page_slots")))
    upcoming = list(Promotion.objects.upcoming().order_by("starts_at"))
    return running, upcoming


def saved_coupons(user):
    """Mã khách đã lưu và còn dùng được."""
    return [s.promotion for s in SavedCoupon.objects.filter(user=user, promotion__in=Promotion.objects.running())
            .select_related("promotion")]
