from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import Brand, Category, Product
from apps.core.utils import format_vnd


def _luminance(hex_color):
    h = (hex_color or "#F3F2EF").lstrip("#")
    if len(h) != 6:
        return 1
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


class PromotionQuerySet(models.QuerySet):
    def running(self, now=None):
        now = now or timezone.now()
        return self.filter(Q(is_active=True), Q(starts_at__isnull=True) | Q(starts_at__lte=now),
                           Q(ends_at__isnull=True) | Q(ends_at__gt=now)).filter(
            Q(usage_limit__isnull=True) | Q(used_count__lt=F("usage_limit")))

    def upcoming(self, now=None):
        now = now or timezone.now()
        return self.filter(is_active=True, starts_at__gt=now)


class Promotion(models.Model):
    class Kind(models.TextChoices):
        AUTO = "auto", "Tự động áp dụng"
        COUPON = "coupon", "Mã giảm giá"
        BUNDLE = "bundle", "Mua kèm"
        INFO = "info", "Chỉ hiển thị thông tin"

    class Audience(models.TextChoices):
        ALL = "all", "Mọi khách hàng"
        MEMBER = "member", "Khách có tài khoản"
        FIRST_ORDER = "first_order", "Khách mua lần đầu"
        STUDENT = "student", "Học sinh, sinh viên (xác minh tại cửa hàng)"

    class DiscountType(models.TextChoices):
        PERCENT = "percent", "Phần trăm"
        AMOUNT = "amount", "Số tiền"

    class BannerMode(models.TextChoices):
        TEXT = "text", "Chữ + ảnh minh hoạ"
        IMAGE = "image", "Ảnh banner"

    name = models.CharField("Tên chương trình (nội bộ)", max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    kind = models.CharField("Loại khuyến mãi", max_length=10, choices=Kind.choices, default=Kind.AUTO)
    tag = models.CharField("Nhóm hiển thị", max_length=60, blank=True, help_text="Ví dụ: Học sinh, sinh viên · Sale 12.12")

    discount_type = models.CharField(max_length=10, choices=DiscountType.choices, default=DiscountType.AMOUNT)
    discount_value = models.DecimalField("Mức giảm", max_digits=14, decimal_places=0, default=0)
    max_discount = models.DecimalField("Giảm tối đa", max_digits=14, decimal_places=0, null=True, blank=True)
    code = models.CharField("Mã giảm giá", max_length=40, unique=True, null=True, blank=True)

    categories = models.ManyToManyField(Category, blank=True, related_name="+", verbose_name="Danh mục áp dụng")
    brands = models.ManyToManyField(Brand, blank=True, related_name="+", verbose_name="Hãng áp dụng")
    products = models.ManyToManyField(Product, blank=True, related_name="promotions", verbose_name="Sản phẩm áp dụng")
    bundle_categories = models.ManyToManyField(Category, blank=True, related_name="+", verbose_name="Mua kèm: danh mục")
    bundle_products = models.ManyToManyField(Product, blank=True, related_name="+", verbose_name="Mua kèm: sản phẩm")
    min_order_value = models.DecimalField("Giá trị tối thiểu", max_digits=14, decimal_places=0, default=0)
    audience = models.CharField("Đối tượng khách", max_length=12, choices=Audience.choices, default=Audience.ALL)
    stackable = models.BooleanField("Cộng dồn với khuyến mãi tự động khác", default=True)

    starts_at = models.DateTimeField("Bắt đầu", null=True, blank=True)
    ends_at = models.DateTimeField("Kết thúc", null=True, blank=True)
    usage_limit = models.PositiveIntegerField("Tổng lượt dùng", null=True, blank=True)
    per_user_limit = models.PositiveIntegerField("Lượt mỗi khách", null=True, blank=True)
    used_count = models.PositiveIntegerField(default=0)
    view_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField("Đang chạy", default=True)
    is_welcome = models.BooleanField("Quà chào mừng khi đăng ký", default=False)
    is_flash_sale = models.BooleanField("Giá sốc có đếm ngược", default=False)

    # Nội dung banner, dùng chung cho các vị trí
    banner_mode = models.CharField(max_length=10, choices=BannerMode.choices, default=BannerMode.TEXT)
    eyebrow = models.CharField("Dòng nhỏ phía trên", max_length=80, blank=True)
    title = models.CharField("Tiêu đề", max_length=160)
    description = models.CharField("Mô tả", max_length=300, blank=True)
    perk_text = models.CharField("Dòng ưu đãi ở trang sản phẩm", max_length=200, blank=True)
    cta_label = models.CharField("Chữ trên nút", max_length=40, blank=True, default="Xem chi tiết")
    link_url = models.CharField("Nút dẫn tới", max_length=300, blank=True, help_text="Để trống: trang chi tiết chương trình")
    illustration = models.ImageField("Ảnh minh hoạ (nền trong suốt)", upload_to="promotions/", blank=True)
    illustration_kind = models.CharField(max_length=20, blank=True, choices=Category.ILLUSTRATIONS,
                                         verbose_name="Hình minh hoạ có sẵn", help_text="Dùng khi chưa tải ảnh minh hoạ")
    image_position = models.CharField(max_length=10, choices=[("right", "Bên phải"), ("left", "Bên trái")], default="right")
    bg_color = models.CharField("Màu nền", max_length=7, default="#F3F2EF")
    banner_image = models.ImageField("Ảnh máy tính", upload_to="promotions/", blank=True)
    banner_image_mobile = models.ImageField("Ảnh điện thoại", upload_to="promotions/", blank=True)
    banner_alt = models.CharField("Mô tả ảnh (alt)", max_length=200, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PromotionQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Khuyến mãi"
        verbose_name_plural = "Khuyến mãi"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("promotions:detail", args=[self.slug])

    @property
    def url(self):
        return self.link_url or self.get_absolute_url()

    @property
    def is_dark(self):
        return _luminance(self.bg_color) < 0.35

    @property
    def is_running(self):
        now = timezone.now()
        return (self.is_active and (not self.starts_at or self.starts_at <= now) and (not self.ends_at or self.ends_at > now)
                and (self.usage_limit is None or self.used_count < self.usage_limit))

    @property
    def is_upcoming(self):
        return self.is_active and self.starts_at and self.starts_at > timezone.now()

    @property
    def usage_pct(self):
        return round(self.used_count * 100 / self.usage_limit) if self.usage_limit else None

    @property
    def amount_label(self):
        """Ví dụ: 200K, 10%, 1,5TR."""
        v = int(self.discount_value)
        if self.discount_type == self.DiscountType.PERCENT:
            return f"{v}%"
        if v >= 1_000_000:
            return f"{v / 1_000_000:g}TR".replace(".", ",")
        return f"{v // 1000}K"

    @property
    def discount_text(self):
        if self.discount_type == self.DiscountType.PERCENT:
            text = f"Giảm {int(self.discount_value)}%"
            return text + (f" (tối đa {format_vnd(self.max_discount)})" if self.max_discount else "")
        return f"Giảm {format_vnd(self.discount_value)}"

    @property
    def condition_text(self):
        parts = []
        if self.discount_type == self.DiscountType.PERCENT and self.max_discount:
            parts.append(f"Tối đa {format_vnd(self.max_discount)}")
        if self.min_order_value:
            parts.append(f"Cho đơn từ {format_vnd(self.min_order_value)}")
        scope = [c.name for c in self.categories.all()] + [b.name for b in self.brands.all()] + [p.name for p in self.products.all()[:3]]
        parts.append(", ".join(scope) if scope else "mọi sản phẩm")
        if self.per_user_limit == 1:
            parts.append("1 lần mỗi khách")
        return " · ".join(parts)

    @property
    def kind_short(self):
        return {"auto": "Tự động", "coupon": "Mã giảm giá", "bundle": "Mua kèm", "info": "Thông tin"}[self.kind]

    @property
    def method_label(self):
        if self.kind == self.Kind.COUPON:
            return "Mã"
        if self.kind == self.Kind.INFO:
            return "Sinh viên" if self.audience == self.Audience.STUDENT else "Tại cửa hàng"
        return "Tự áp dụng"


class PromotionPlacement(models.Model):
    class Slot(models.TextChoices):
        HOME_HERO = "home_hero", "Trang chủ: ô lớn"
        HOME_STRIP = "home_strip", "Trang chủ: dải ưu đãi"
        CATEGORY = "category", "Banner trong trang danh mục"
        PRODUCT = "product", "Ô ưu đãi ở trang chi tiết sản phẩm"
        PROMO_PAGE = "promo_page", "Trang Khuyến mãi"
        CART = "cart", "Giỏ hàng"

    promotion = models.ForeignKey(Promotion, on_delete=models.CASCADE, related_name="placements")
    slot = models.CharField(max_length=20, choices=Slot.choices)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                                 help_text="Chỉ dùng cho banner trong trang danh mục")
    priority = models.PositiveSmallIntegerField("Ưu tiên", default=1, help_text="1 là cao nhất")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["slot", "priority", "id"]
        verbose_name = "Vị trí hiển thị"
        verbose_name_plural = "Vị trí hiển thị"

    def __str__(self):
        return f"{self.get_slot_display()} · {self.promotion}"

    SHORT = {"home_hero": "Trang chủ: ô lớn", "home_strip": "Trang chủ: dải ưu đãi", "category": "Banner danh mục",
             "product": "Chi tiết sản phẩm", "promo_page": "Trang Khuyến mãi", "cart": "Giỏ hàng"}

    @property
    def short_label(self):
        return self.SHORT.get(self.slot, self.get_slot_display())


class PromotionUsage(models.Model):
    promotion = models.ForeignKey(Promotion, on_delete=models.CASCADE, related_name="usages")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="promotion_usages")
    amount = models.DecimalField(max_digits=14, decimal_places=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("promotion", "order")]


class SavedCoupon(models.Model):
    """Mã khách đã bấm "Lưu mã", tự hiện ở giỏ hàng."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_coupons")
    promotion = models.ForeignKey(Promotion, on_delete=models.CASCADE, related_name="saved_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "promotion")]
        ordering = ["-created_at"]
