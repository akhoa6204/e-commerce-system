from django import forms

from apps.core.forms import StyledModelForm
from apps.core.utils import slugify_vi, unique_slug

from .models import Promotion, PromotionPlacement

DT = forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")
BANNER_FIELDS = ["banner_mode", "eyebrow", "title", "description", "perk_text", "cta_label", "link_url", "illustration_kind",
                 "image_position", "bg_color", "banner_alt"]


class PromotionForm(StyledModelForm):
    class Meta:
        model = Promotion
        fields = ["name", "kind", "tag", "discount_type", "discount_value", "max_discount", "code", "categories", "brands", "products",
                  "bundle_categories", "bundle_products", "min_order_value", "audience", "stackable", "starts_at", "ends_at",
                  "usage_limit", "per_user_limit", "is_welcome", "is_flash_sale", *BANNER_FIELDS, "illustration",
                  "banner_image", "banner_image_mobile"]
        widgets = {"starts_at": DT, "ends_at": DT, "kind": forms.RadioSelect, "discount_type": forms.RadioSelect,
                   "banner_mode": forms.RadioSelect, "description": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("categories", "brands", "products", "bundle_categories", "bundle_products"):
            self.fields[name].required = False
        self.fields["starts_at"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["ends_at"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["code"].required = False
        self.fields["illustration_kind"].required = False
        self.fields["image_position"].label = "Vị trí ảnh minh hoạ"

    def clean_code(self):
        code = (self.cleaned_data.get("code") or "").strip().upper().replace(" ", "")
        return code or None

    def clean(self):
        data = super().clean()
        kind = data.get("kind")
        if kind == Promotion.Kind.COUPON and not data.get("code"):
            self.add_error("code", "Mã giảm giá cần có mã để khách nhập.")
        if kind != Promotion.Kind.COUPON:
            data["code"] = None
        if kind != Promotion.Kind.INFO:
            if not data.get("discount_value"):
                self.add_error("discount_value", "Vui lòng nhập mức giảm.")
            elif data.get("discount_type") == Promotion.DiscountType.PERCENT and data["discount_value"] > 100:
                self.add_error("discount_value", "Phần trăm giảm tối đa 100%.")
        if kind == Promotion.Kind.BUNDLE and not (data.get("bundle_categories") or data.get("bundle_products")):
            self.add_error("bundle_products", "Chọn nhóm sản phẩm mua kèm.")
        if data.get("starts_at") and data.get("ends_at") and data["ends_at"] <= data["starts_at"]:
            self.add_error("ends_at", "Thời gian kết thúc phải sau thời gian bắt đầu.")
        if data.get("banner_mode") == Promotion.BannerMode.IMAGE and not (data.get("banner_image") or self.instance.banner_image):
            self.add_error("banner_image", "Tải ảnh banner hoặc chuyển sang dạng chữ.")
        bg = data.get("bg_color") or ""
        if bg and not (bg.startswith("#") and len(bg) == 7):
            self.add_error("bg_color", "Mã màu dạng #RRGGBB.")
        return data

    def save(self, commit=True):
        obj = super().save(commit=False)
        if not obj.slug:
            obj.slug = unique_slug(obj, slugify_vi(obj.title or obj.name))
        if commit:
            obj.save()
            self.save_m2m()
        return obj


def save_placements(promotion, post):
    """Vị trí hiển thị từ form: slot-<key>=on, prio-<key>=n, slot-category-cats=[ids]."""
    keep = []
    for slot, _ in PromotionPlacement.Slot.choices:
        if not post.get(f"slot-{slot}"):
            continue
        try:
            priority = max(1, min(99, int(post.get(f"prio-{slot}") or 1)))
        except ValueError:
            priority = 1
        cats = [int(c) for c in post.getlist(f"cats-{slot}") if c.isdigit()] if slot == "category" else [None]
        for cat in cats or ([None] if slot != "category" else []):
            pl, _ = PromotionPlacement.objects.update_or_create(promotion=promotion, slot=slot, category_id=cat,
                                                               defaults={"priority": priority, "is_active": True})
            keep.append(pl.pk)
    promotion.placements.exclude(pk__in=keep).delete()
