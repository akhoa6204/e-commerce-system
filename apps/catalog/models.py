"""
Danh mục sản phẩm.

Product (iPhone 16 Pro Max)
  └─ Option: phiên bản (256GB, 512GB...)
       └─ OptionColor: biến thể bán được (màu), có SKU, giá, tồn kho riêng.
Mỗi sản phẩm có đúng một biến thể mặc định (OptionColor.is_default).
"""
from decimal import Decimal

from django.db import models, transaction
from django.db.models import Min, Sum
from django.urls import reverse
from django.utils.functional import cached_property

from apps.core.utils import slugify_vi, unique_slug


class Category(models.Model):
    name = models.CharField("Tên danh mục", max_length=120)
    slug = models.SlugField("Đường dẫn", max_length=140, unique=True)
    description = models.CharField("Mô tả ngắn", max_length=255, blank=True)
    image = models.ImageField("Ảnh minh hoạ", upload_to="categories/", blank=True)
    order = models.PositiveIntegerField("Thứ tự", default=0)
    show_in_menu = models.BooleanField("Hiện trên menu", default=True)
    option_label = models.CharField("Tên gọi phiên bản", max_length=40, default="Phiên bản", help_text="Ví dụ: Phiên bản, Cấu hình, Kích thước")
    ILLUSTRATIONS = [
        ("phone", "Điện thoại"), ("laptop", "Laptop"), ("monitor", "Màn hình"), ("tablet", "Máy tính bảng"),
        ("headphone", "Tai nghe"), ("watch", "Đồng hồ"), ("mouse", "Chuột, bàn phím"), ("charger", "Sạc, cáp"),
    ]
    illustration = models.CharField("Hình minh hoạ", max_length=20, default="phone", choices=ILLUSTRATIONS)
    is_active = models.BooleanField("Đang hiển thị", default=True)
    # Mẫu thông số: [{"group": "Màn hình", "fields": [{"name": "Kích thước", "filter": false}, ...]}, ...]
    spec_template = models.JSONField("Mẫu thông số kỹ thuật", default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Danh mục"
        verbose_name_plural = "Danh mục"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:category", args=[self.slug])

    @property
    def spec_field_count(self):
        return sum(len(g.get("fields", [])) for g in self.spec_template or [])

    @property
    def filter_fields(self):
        """Các trường thông số được dùng làm bộ lọc ở trang danh mục."""
        return [
            (g["group"], f["name"])
            for g in self.spec_template or []
            for f in g.get("fields", [])
            if f.get("filter")
        ]


class Brand(models.Model):
    name = models.CharField("Tên hãng", max_length=120)
    slug = models.SlugField("Đường dẫn", max_length=140, unique=True)
    origin = models.CharField("Xuất xứ", max_length=120, blank=True)
    description = models.CharField("Mô tả ngắn", max_length=255, blank=True)
    show_on_home = models.BooleanField("Hiện ở dải logo trang chủ", default=True)
    logo = models.ImageField("Logo", upload_to="brands/", blank=True)
    order = models.PositiveIntegerField("Thứ tự", default=0)
    is_active = models.BooleanField("Đang hiển thị", default=True)
    categories = models.ManyToManyField(Category, blank=True, related_name="brands", verbose_name="Danh mục kinh doanh")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Hãng"
        verbose_name_plural = "Hãng"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name)
        super().save(*args, **kwargs)


class Tag(models.Model):
    """Nhu cầu / nhóm sản phẩm trong danh mục: Gaming, Mỏng nhẹ, Học tập..."""

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="tags")
    name = models.CharField("Tên", max_length=80)
    slug = models.SlugField(max_length=100)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        unique_together = [("category", "slug")]
        verbose_name = "Nhu cầu"
        verbose_name_plural = "Nhu cầu"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify_vi(self.name)
        super().save(*args, **kwargs)


class ProductQuerySet(models.QuerySet):
    def visible(self):
        return self.filter(is_active=True, category__is_active=True)

    def for_cards(self):
        """Prefetch đủ dữ liệu để render thẻ sản phẩm mà không phát sinh truy vấn N+1."""
        return self.select_related("category", "brand").prefetch_related("options__colors", "images")

    def with_price(self):
        return self.annotate(
            min_price=Min("options__colors__price", filter=models.Q(options__colors__is_active=True, options__is_active=True)),
            total_stock=Sum("options__colors__stock", filter=models.Q(options__colors__is_active=True, options__is_active=True)),
        )


class Product(models.Model):
    class Label(models.TextChoices):
        NEW = "new", "Mới"
        INSTALLMENT = "installment", "Trả góp 0%"
        BESTSELLER = "bestseller", "Bán chạy"
        SALE = "sale", "Giảm giá"
        GIFT = "gift", "Quà tặng kèm"

    name = models.CharField("Tên sản phẩm", max_length=200)
    slug = models.SlugField("Đường dẫn", max_length=220, unique=True)
    code = models.CharField("Mã sản phẩm", max_length=40, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products", verbose_name="Danh mục")
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name="products", verbose_name="Hãng")
    tags = models.ManyToManyField(Tag, blank=True, related_name="products", verbose_name="Nhu cầu")
    subtitle = models.CharField("Thông số tóm tắt", max_length=160, blank=True, help_text='Ví dụ: 6.9" · A18 Pro · 256GB')
    description = models.TextField("Mô tả sản phẩm (HTML)", blank=True)
    labels = models.JSONField("Nhãn", default=list, blank=True)
    perks = models.TextField("Ưu đãi kèm theo", blank=True, help_text="Mỗi dòng một ưu đãi")
    warranty = models.CharField("Bảo hành", max_length=120, blank=True, default="Bảo hành 12 tháng")

    is_active = models.BooleanField("Đang bán", default=True)
    is_featured = models.BooleanField("Nổi bật ở trang chủ", default=False)
    allow_preorder = models.BooleanField("Cho phép đặt trước khi hết hàng", default=False)

    meta_title = models.CharField("Tiêu đề trên Google", max_length=60, blank=True)
    meta_description = models.CharField("Mô tả trên Google", max_length=160, blank=True)

    sold_count = models.PositiveIntegerField("Đã bán", default=0)
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    rating_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Sản phẩm"
        verbose_name_plural = "Sản phẩm"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name, max_length=220)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:product", args=[self.category.slug, self.slug])

    @property
    def label_names(self):
        names = dict(self.Label.choices)
        return [names[k] for k in self.labels or [] if k in names]

    @property
    def perk_list(self):
        return [p.strip() for p in (self.perks or "").splitlines() if p.strip()]

    @property
    def default_variant(self):
        """Biến thể mặc định; nếu chưa đặt thì lấy biến thể còn hàng rẻ nhất."""
        qs = OptionColor.objects.filter(option__product=self, is_active=True, option__is_active=True).select_related("option")
        return (
            qs.filter(is_default=True).first()
            or qs.filter(stock__gt=0).order_by("price").first()
            or qs.order_by("price").first()
        )

    @cached_property
    def card_variant(self):
        """Biến thể hiển thị trên thẻ sản phẩm (dùng dữ liệu đã prefetch: options__colors)."""
        variants = [c for o in self.options.all() if o.is_active for c in o.colors.all() if c.is_active]
        if not variants:
            return None
        for v in variants:
            if v.is_default:
                return v
        in_stock = [v for v in variants if v.stock > 0]
        return min(in_stock or variants, key=lambda v: v.price)

    @cached_property
    def card_image(self):
        images = list(self.images.all())
        general = [i for i in images if i.variant_id is None]
        own = [i for i in images if self.card_variant and i.variant_id == self.card_variant.pk]
        pool = own or general or images
        return pool[0].image if pool else None

    @property
    def card_label(self):
        names = self.label_names
        return names[0] if names else ""

    @property
    def cover(self):
        img = self.images.filter(variant__isnull=True).first() or self.images.first()
        return img.image if img else None

    def spec_groups(self, option=None):
        """[(group, [(name, value), ...]), ...] theo thứ tự mẫu thông số của danh mục.
        Nếu truyền option thì thông số riêng của phiên bản sẽ ghi đè."""
        values = {(s.group, s.name): s.value for s in self.specs.all()}
        if option is not None:
            for key, value in (option.specs or {}).items():
                group, _, name = key.partition("|")
                if value:
                    values[(group, name)] = value
        result, seen = [], set()
        for g in self.category.spec_template or []:
            rows = []
            for f in g.get("fields", []):
                key = (g["group"], f["name"])
                seen.add(key)
                if values.get(key):
                    rows.append((f["name"], values[key]))
            if rows:
                result.append((g["group"], rows))
        extra = {}
        for (group, name), value in values.items():
            if (group, name) not in seen and value:
                extra.setdefault(group, []).append((name, value))
        result.extend(extra.items())
        return result

    @transaction.atomic
    def refresh_rating(self):
        from django.db.models import Avg, Count

        # Khóa sản phẩm: hai đánh giá gửi cùng lúc thì lần tính sau thấy đủ cả hai.
        Product.objects.select_for_update(no_key=True).filter(pk=self.pk).first()
        agg = self.reviews.filter(is_visible=True).aggregate(avg=Avg("rating"), n=Count("id")) if hasattr(self, "reviews") else {}
        self.rating_avg = agg.get("avg") or 0
        self.rating_count = agg.get("n") or 0
        self.save(update_fields=["rating_avg", "rating_count"])


class ProductSlugRedirect(models.Model):
    """Đường dẫn cũ của sản phẩm, tự chuyển hướng 301 về đường dẫn mới."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="old_slugs")
    slug = models.SlugField(max_length=220, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ProductSpec(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="specs")
    group = models.CharField(max_length=120)
    name = models.CharField(max_length=120)
    value = models.TextField(blank=True)

    class Meta:
        unique_together = [("product", "group", "name")]
        indexes = [models.Index(fields=["group", "name", "value"])]


class Option(models.Model):
    """Phiên bản của sản phẩm (dung lượng, cấu hình...)."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="options")
    name = models.CharField("Tên phiên bản", max_length=120)
    slug = models.SlugField(max_length=140)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    # Thông số riêng của phiên bản, ghi đè thông số sản phẩm: {"Bộ nhớ|RAM": "16GB"}
    specs = models.JSONField("Thông số riêng", default=dict, blank=True)

    class Meta:
        ordering = ["order", "id"]
        unique_together = [("product", "slug")]
        verbose_name = "Phiên bản"
        verbose_name_plural = "Phiên bản"

    def __str__(self):
        return f"{self.product.name} {self.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name, queryset=Option.objects.filter(product_id=self.product_id))
        super().save(*args, **kwargs)

    @property
    def min_price(self):
        return self.colors.filter(is_active=True).aggregate(p=Min("price"))["p"]


class OptionColor(models.Model):
    """Biến thể bán được: một màu của một phiên bản, có SKU, giá và tồn kho riêng."""

    option = models.ForeignKey(Option, on_delete=models.CASCADE, related_name="colors")
    color = models.CharField("Màu", max_length=80)
    color_hex = models.CharField("Mã màu", max_length=9, default="#D6D3CC")
    slug = models.SlugField(max_length=100)
    sku = models.CharField("SKU", max_length=60, unique=True)
    price = models.DecimalField("Giá bán", max_digits=14, decimal_places=0)
    compare_price = models.DecimalField("Giá gốc", max_digits=14, decimal_places=0, null=True, blank=True)
    stock = models.IntegerField("Tồn kho", default=0)
    is_default = models.BooleanField("Biến thể mặc định", default=False)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        unique_together = [("option", "slug")]
        verbose_name = "Biến thể"
        verbose_name_plural = "Biến thể"

    def __str__(self):
        return f"{self.option} · {self.color}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify_vi(self.color)
        if not self.sku:
            self.sku = self._make_sku()
        super().save(*args, **kwargs)
        if self.is_default:
            OptionColor.objects.filter(option__product_id=self.option.product_id).exclude(pk=self.pk).update(is_default=False)

    def _make_sku(self):
        product = self.option.product
        base = (product.code or slugify_vi(product.name)[:10]).upper()
        sku = f"{base}-{slugify_vi(self.option.name)}-{self.slug}".upper()[:56]
        candidate, i = sku, 2
        while OptionColor.objects.filter(sku=candidate).exclude(pk=self.pk).exists():
            candidate = f"{sku}-{i}"
            i += 1
        return candidate

    @property
    def product(self):
        return self.option.product

    @property
    def title(self):
        return f"{self.option.product.name} {self.option.name}"

    @property
    def variant_label(self):
        return f"{self.option.name} · {self.color}"

    @property
    def discount_amount(self):
        if self.compare_price and self.compare_price > self.price:
            return self.compare_price - self.price
        return Decimal(0)

    @property
    def in_stock(self):
        return self.stock > 0

    @property
    def image(self):
        img = self.images.first() or self.option.product.images.filter(variant__isnull=True).first()
        return img.image if img else None

    def get_absolute_url(self):
        return f"{self.option.product.get_absolute_url()}?phien-ban={self.option.slug}&mau={self.slug}"


class ProductImage(models.Model):
    """Ảnh sản phẩm; gán variant để ảnh chỉ hiện khi khách chọn màu đó."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    variant = models.ForeignKey(OptionColor, on_delete=models.CASCADE, null=True, blank=True, related_name="images")
    image = models.ImageField(upload_to="products/%Y/%m/")
    caption = models.CharField(max_length=120, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
