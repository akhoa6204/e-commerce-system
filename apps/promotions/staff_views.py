"""Khu quản trị khuyến mãi."""
import json

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.catalog.models import Brand, Category, Product
from apps.orders.models import Order
from apps.orders.staff_views import staff_required

from .models import Promotion, PromotionPlacement
from .staff_forms import BANNER_FIELDS, PromotionForm, save_placements

SLOT_HINTS = {
    "home_hero": "Slider lớn đầu trang chủ, tối đa 5 chương trình",
    "home_strip": "Một trong 4 ô dưới slider trang chủ",
    "category": "Hiện giữa lưới sản phẩm của danh mục được chọn",
    "product": "Dòng trong khung “Ưu đãi kèm theo” của sản phẩm đủ điều kiện",
    "promo_page": "Thẻ chương trình trên trang /khuyen-mai",
    "cart": "Gợi ý khi giỏ gần đủ điều kiện",
}
KIND_HINTS = {
    "auto": "Tự áp dụng khi đơn hoặc sản phẩm đủ điều kiện, khách không cần nhập mã.",
    "coupon": "Khách nhập hoặc lưu mã. Giới hạn tổng lượt và lượt mỗi khách.",
    "bundle": "Giảm khi trong giỏ có đủ các sản phẩm của nhóm.",
    "info": "Chỉ hiển thị, xử lý tại cửa hàng (thu cũ đổi mới, quà tặng).",
}
BG_PRESETS = ["#F3F2EF", "#111111", "#1F6F5C", "#B42318", "#1E3A8A", "#FDECC8", "#E8F1EC", "#F5E6E8"]


def status_of(p, now):
    if not p.is_active:
        return "paused", "Tạm dừng", "neutral"
    if p.starts_at and p.starts_at > now:
        return "upcoming", "Sắp diễn ra", "info"
    if (p.ends_at and p.ends_at <= now) or (p.usage_limit is not None and p.used_count >= p.usage_limit):
        return "ended", "Đã kết thúc", "outline"
    return "running", "Đang chạy", "ok"


@staff_required
def promo_list(request):
    now = timezone.now()
    p = request.GET
    qs = Promotion.objects.prefetch_related("placements__category", "categories", "brands", "products").order_by("-created_at")
    if p.get("q"):
        qs = qs.filter(Q(name__icontains=p["q"]) | Q(code__icontains=p["q"]) | Q(title__icontains=p["q"]))
    if p.get("loai"):
        qs = qs.filter(kind=p["loai"])
    if p.get("vi-tri"):
        qs = qs.filter(placements__slot=p["vi-tri"]).distinct()
    rows = []
    for promo in qs:
        promo.status_key, promo.status_label, promo.status_tone = status_of(promo, now)
        rows.append(promo)
    counts = {}
    for r in rows:
        counts[r.status_key] = counts.get(r.status_key, 0) + 1
    tab = p.get("status", "")
    tabs = [("", "Tất cả", len(rows)), ("running", "Đang chạy", counts.get("running", 0)), ("upcoming", "Sắp diễn ra", counts.get("upcoming", 0)),
            ("ended", "Đã kết thúc", counts.get("ended", 0)), ("paused", "Tạm dừng", counts.get("paused", 0))]
    if tab:
        rows = [r for r in rows if r.status_key == tab]
    page = Paginator(rows, 20).get_page(p.get("page"))
    return render(request, "promotions/staff/list.html", {
        "page": page, "tabs": tabs, "tab": tab, "params": p, "kinds": Promotion.Kind.choices, "slots": PromotionPlacement.Slot.choices,
        "kind_hints": [(k, label, KIND_HINTS[k]) for k, label in Promotion.Kind.choices],
    })


def _picker_items():
    """Danh sách cho ô chọn phạm vi áp dụng (danh mục, hãng, sản phẩm)."""
    items = [{"t": "categories", "id": c.pk, "label": f"Danh mục: {c.name}"} for c in Category.objects.order_by("order")]
    items += [{"t": "brands", "id": b.pk, "label": f"Hãng: {b.name}"} for b in Brand.objects.order_by("name")]
    items += [{"t": "products", "id": pr.pk, "label": pr.name} for pr in Product.objects.order_by("name").only("id", "name")]
    return items


def _selected(form, prefix=""):
    out = []
    for t in ("categories", "brands", "products"):
        name = prefix + t
        if name not in form.fields:
            continue
        for v in form[name].value() or []:
            out.append({"t": t, "id": int(getattr(v, "pk", v))})
    return out


def _stats(promo):
    if not promo.pk:
        return None
    usages = promo.usages.all()
    return {
        "uses": usages.count() or promo.used_count,
        "revenue": Order.objects.filter(promotion_usages__promotion=promo).exclude(status=Order.Status.CANCELLED).aggregate(s=Sum("total"))["s"] or 0,
        "discount": usages.aggregate(s=Sum("amount"))["s"] or 0,
        "views": promo.view_count,
    }


@staff_required
def promo_edit(request, pk=None):
    promo = get_object_or_404(Promotion, pk=pk) if pk else Promotion(bg_color="#F3F2EF", cta_label="Xem chi tiết")
    form = PromotionForm(request.POST or None, request.FILES or None, instance=promo)
    if request.method == "POST":
        if form.is_valid():
            promo = form.save()
            save_placements(promo, request.POST)
            messages.success(request, f"Đã lưu {promo.name}.")
            return redirect("staff_promotions:edit", pk=promo.pk)
        messages.error(request, "Vui lòng kiểm tra lại các trường được đánh dấu.")
    placements = {}
    if request.method == "POST":
        for slot, _ in PromotionPlacement.Slot.choices:
            if request.POST.get(f"slot-{slot}"):
                placements[slot] = {"priority": request.POST.get(f"prio-{slot}") or 1, "cats": [int(c) for c in request.POST.getlist(f"cats-{slot}") if c.isdigit()]}
    elif promo.pk:
        for pl in promo.placements.all():
            entry = placements.setdefault(pl.slot, {"priority": pl.priority, "cats": []})
            if pl.category_id:
                entry["cats"].append(pl.category_id)
    slots = [(k, label, SLOT_HINTS[k], placements.get(k)) for k, label in PromotionPlacement.Slot.choices]
    now = timezone.now()
    return render(request, "promotions/staff/edit.html", {
        "form": form, "promo": promo, "slots": slots, "categories": Category.objects.order_by("order"),
        "picker_json": json.dumps(_picker_items()), "scope_json": json.dumps(_selected(form)),
        "bundle_json": json.dumps(_selected(form, "bundle_")), "stats": _stats(promo), "bg_presets": BG_PRESETS,
        "status": status_of(promo, now) if promo.pk else None, "placed_count": sum(1 for s in slots if s[3]),
    })


@staff_required
@require_POST
def promo_preview(request, pk=None):
    """htmx: xem trước banner với nội dung đang sửa (chưa lưu)."""
    promo = Promotion.objects.filter(pk=pk).first() if pk else None
    promo = promo or Promotion()
    for f in BANNER_FIELDS:
        if f in request.POST:
            setattr(promo, f, request.POST[f])
    if request.POST.get("discount_value", "").isdigit():
        promo.discount_value = int(request.POST["discount_value"])
    promo.discount_type = request.POST.get("discount_type") or promo.discount_type
    if request.POST.get("max_discount", "").isdigit():
        promo.max_discount = int(request.POST["max_discount"])
    promo.slug = promo.slug or "xem-truoc"
    return render(request, "promotions/staff/partials/preview.html", {"promo": promo})


@staff_required
@require_POST
def promo_toggle(request, pk):
    promo = get_object_or_404(Promotion, pk=pk)
    promo.is_active = not promo.is_active
    promo.save(update_fields=["is_active", "updated_at"])
    messages.success(request, f"{promo.name}: {'đã tiếp tục chạy' if promo.is_active else 'đã tạm dừng'}.")
    return redirect("staff_promotions:edit", pk=pk)


@staff_required
@require_POST
def promo_delete(request, pk):
    promo = get_object_or_404(Promotion, pk=pk)
    if promo.usages.exists():
        messages.error(request, "Khuyến mãi đã được dùng trong đơn hàng nên không xoá được. Bạn có thể tạm dừng.")
        return redirect("staff_promotions:edit", pk=pk)
    promo.delete()
    messages.success(request, "Đã xoá khuyến mãi.")
    return redirect("staff_promotions:list")
