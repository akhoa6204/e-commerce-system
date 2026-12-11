from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.catalog.models import Product
from apps.core.utils import slugify_vi

from . import services
from .models import Promotion, SavedCoupon

KIND_FILTERS = [("ma", "Mã giảm giá", "coupon"), ("mua-kem", "Mua kèm", "bundle")]


def _flash_products(promo, limit=8):
    """Sản phẩm của chương trình giá sốc kèm giá sau giảm."""
    rows = []
    for product in promo.products.all().visible().for_cards()[:limit]:
        v = product.card_variant
        if not v:
            continue
        sale = v.price - services._discount_on(promo, v.price)
        rows.append({"product": product, "variant": v, "price": sale, "compare": v.compare_price or v.price,
                     "saved": (v.compare_price or v.price) - sale})
    return rows


def index(request):
    running, upcoming = services.page_promotions()
    saved_ids = set(SavedCoupon.objects.filter(user=request.user).values_list("promotion_id", flat=True)) if request.user.is_authenticated else set()
    kind_labels = {label for _, label, _ in KIND_FILTERS}
    tags = sorted({p.tag for p in running + upcoming if p.tag and p.tag not in kind_labels})
    chips = [("", "Tất cả")] + [(k, label) for k, label, _ in KIND_FILTERS] + [(slugify_vi(t), t) for t in tags]
    if upcoming:
        chips.append(("sap-dien-ra", "Sắp diễn ra"))
    key = request.GET.get("loai", "")
    kind_of = {k: kind for k, _, kind in KIND_FILTERS}

    def keep(p):
        if not key:
            return True
        if key in kind_of:
            return p.kind == kind_of[key]
        return slugify_vi(p.tag) == key if p.tag else False

    def page_priority(p):
        return min((pl.priority for pl in getattr(p, "page_slots", [])), default=99)

    pool = upcoming if key == "sap-dien-ra" else running
    shown = [p for p in pool if keep(p) or key == "sap-dien-ra"]
    coupons = [p for p in shown if p.kind == Promotion.Kind.COUPON and not p.is_welcome]
    for c in coupons:
        c.saved = c.pk in saved_ids
    flash = [p for p in shown + ([] if key == "sap-dien-ra" else [u for u in upcoming if u.is_flash_sale and keep(u)]) if p.is_flash_sale]
    flash_sections = [{"promo": p, "rows": _flash_products(p), "upcoming": bool(p.is_upcoming)} for p in flash]
    programs = sorted((p for p in shown if p.kind != Promotion.Kind.COUPON and not p.is_flash_sale
                       and (key == "sap-dien-ra" or getattr(p, "page_slots", None))), key=page_priority)
    coupons.sort(key=page_priority)
    return render(request, "promotions/index.html", {
        "chips": chips, "current": key, "coupons": coupons, "programs": programs, "flash_sections": flash_sections,
        "running_count": len(running), "saved_count": len(saved_ids), "now": timezone.now(),
        "crumbs": [("Trang chủ", "/"), ("Khuyến mãi", None)],
    })


def detail(request, slug):
    promo = get_object_or_404(Promotion.objects.filter(is_active=True), slug=slug)
    Promotion.objects.filter(pk=promo.pk).update(view_count=F("view_count") + 1)
    saved = request.user.is_authenticated and SavedCoupon.objects.filter(user=request.user, promotion=promo).exists()
    products = Product.objects.visible().for_cards()
    if promo.products.exists() or promo.categories.exists() or promo.brands.exists():
        from django.db.models import Q

        products = products.filter(Q(pk__in=promo.products.all()) | Q(category__in=promo.categories.all())
                                   | Q(brand__in=promo.brands.all())).distinct()
    return render(request, "promotions/detail.html", {
        "promo": promo, "saved": saved, "products": products[:12],
        "crumbs": [("Trang chủ", "/"), ("Khuyến mãi", "/khuyen-mai/"), (promo.title, None)],
        "flash_rows": _flash_products(promo, 12) if promo.is_flash_sale else None,
    })


@login_required
@require_POST
def save_coupon(request, slug):
    promo = get_object_or_404(Promotion.objects.running(), slug=slug, kind=Promotion.Kind.COUPON)
    SavedCoupon.objects.get_or_create(user=request.user, promotion=promo)
    if request.headers.get("HX-Request"):
        return render(request, "promotions/partials/saved_button.html", {"promo": promo})
    messages.success(request, f"Đã lưu mã {promo.code}. Mã sẽ hiện ở giỏ hàng.")
    return redirect(request.POST.get("next") or "promotions:index")
