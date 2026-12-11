from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.catalog.models import Brand, Category, OptionColor

GRADES = [("A", "Loại A"), ("B", "Loại B"), ("C", "Loại C")]


class DeviceType(models.Model):
    """Loại máy thu cũ (điện thoại, máy tính bảng, laptop...) với các ô thông tin nhân viên nhập trên phiếu."""

    name = models.CharField("Tên loại máy", max_length=80)
    slug = models.SlugField(max_length=80, unique=True)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                 help_text="Danh mục máy mới tương ứng (để tính trợ giá)")
    illustration = models.CharField(max_length=20, choices=Category.ILLUSTRATIONS, default="phone")
    # [{"key": "imei", "label": "IMEI", "required": true}, ...]
    info_fields = models.JSONField("Ô thông tin máy cũ", default=list, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField("Bật trên phiếu thu và trang ước tính", default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Loại máy thu cũ"
        verbose_name_plural = "Loại máy thu cũ"

    def __str__(self):
        return self.name


class CheckItem(models.Model):
    """Mục kiểm tra tình trạng. brand trống là mục chung; có brand là mục riêng của hãng (có thể thay mục chung)."""

    device_type = models.ForeignKey(DeviceType, on_delete=models.CASCADE, related_name="check_items")
    brand = models.ForeignKey(Brand, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    replaces = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="overrides",
                                 help_text="Mục chung bị thay thế khi máy thuộc hãng này")
    name = models.CharField("Tên mục", max_length=120)
    hint = models.CharField("Gợi ý cách kiểm tra", max_length=160, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Mục kiểm tra"
        verbose_name_plural = "Mục kiểm tra"

    def __str__(self):
        return f"{self.device_type} · {self.brand or 'chung'} · {self.name}"


class CheckOption(models.Model):
    class Action(models.TextChoices):
        NONE = "none", "Không trừ"
        DEDUCT = "deduct", "Trừ số tiền"
        REJECT = "reject", "Không thu máy"

    item = models.ForeignKey(CheckItem, on_delete=models.CASCADE, related_name="options")
    label = models.CharField("Lựa chọn", max_length=80)
    action = models.CharField("Cách tính", max_length=10, choices=Action.choices, default=Action.NONE)
    amount = models.DecimalField("Mức trừ", max_digits=12, decimal_places=0, default=0)
    grade = models.CharField("Xếp loại tối đa", max_length=1, choices=GRADES, default="A",
                             help_text="Chọn lựa chọn này thì máy không thể cao hơn loại này")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.label


class TradePrice(models.Model):
    """Bảng giá thu: giá tối đa theo dòng máy, dung lượng/cấu hình và loại A/B/C."""

    device_type = models.ForeignKey(DeviceType, on_delete=models.CASCADE, related_name="prices")
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name="+")
    model_name = models.CharField("Dòng máy", max_length=120)
    variant = models.CharField("Dung lượng / cấu hình", max_length=60)
    price_a = models.DecimalField("Loại A", max_digits=12, decimal_places=0)
    price_b = models.DecimalField("Loại B", max_digits=12, decimal_places=0)
    price_c = models.DecimalField("Loại C", max_digits=12, decimal_places=0)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["device_type__order", "brand__name", "-price_a"]
        unique_together = [("device_type", "model_name", "variant")]
        verbose_name = "Giá thu"
        verbose_name_plural = "Bảng giá thu"

    def __str__(self):
        return f"{self.model_name} {self.variant}"

    def price_for(self, grade):
        return {"A": self.price_a, "B": self.price_b, "C": self.price_c}[grade]


class TradeBonus(models.Model):
    """Trợ giá đổi mới khi khách mua máy mới thuộc danh mục và mức giá này."""

    label = models.CharField(max_length=120, help_text="Ví dụ: Điện thoại mới từ 20 triệu")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="+")
    min_price = models.DecimalField("Giá máy mới từ", max_digits=12, decimal_places=0, default=0)
    amount = models.DecimalField("Trợ giá", max_digits=12, decimal_places=0)

    class Meta:
        ordering = ["category", "-min_price"]
        verbose_name = "Trợ giá đổi mới"
        verbose_name_plural = "Trợ giá đổi mới"

    def __str__(self):
        return self.label


class TradeIn(models.Model):
    """Phiếu thu máy cũ."""

    class Status(models.TextChoices):
        PENDING = "pending", "Chờ định giá"
        QUOTED = "quoted", "Đã báo giá"
        COLLECTED = "collected", "Đã thu máy"
        DECLINED = "declined", "Khách không đồng ý"
        CANCELLED = "cancelled", "Đã huỷ"

    class Channel(models.TextChoices):
        COUNTER = "counter", "Tại quầy"
        ONLINE = "online", "Đặt lịch online"

    code = models.CharField(max_length=20, unique=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    channel = models.CharField("Hình thức", max_length=10, choices=Channel.choices, default=Channel.COUNTER)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="tradeins")
    full_name = models.CharField("Họ tên", max_length=150)
    phone = models.CharField("Số điện thoại", max_length=20)
    store = models.CharField("Cửa hàng", max_length=200, blank=True)
    appointment_at = models.DateTimeField("Hẹn định giá", null=True, blank=True)

    device_type = models.ForeignKey(DeviceType, on_delete=models.PROTECT, related_name="tradeins")
    brand = models.ForeignKey(Brand, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    price_row = models.ForeignKey(TradePrice, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    model_name = models.CharField("Dòng máy", max_length=120)
    variant = models.CharField("Dung lượng / cấu hình", max_length=60, blank=True)
    info = models.JSONField("Thông tin máy", default=dict, blank=True)  # {"imei": "...", "color": "..."}
    # [{"item": "Màn hình", "option": "Xước nhẹ", "amount": 300000, "grade": "A", "reject": false}]
    results = models.JSONField("Kết quả kiểm tra", default=list, blank=True)
    grade = models.CharField("Xếp loại", max_length=1, choices=GRADES, blank=True)
    base_price = models.DecimalField("Giá theo bảng giá", max_digits=12, decimal_places=0, default=0)
    deductions = models.DecimalField("Tổng trừ", max_digits=12, decimal_places=0, default=0)
    offer_price = models.DecimalField("Giá thu", max_digits=12, decimal_places=0, default=0)
    bonus = models.DecimalField("Trợ giá đổi mới", max_digits=12, decimal_places=0, default=0)
    bonus_label = models.CharField(max_length=120, blank=True)
    new_variant = models.ForeignKey(OptionColor, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                    verbose_name="Máy mới khách mua")
    order = models.ForeignKey("orders.Order", null=True, blank=True, on_delete=models.SET_NULL, related_name="tradeins")
    note = models.TextField("Ghi chú", blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    collected_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Phiếu thu cũ"
        verbose_name_plural = "Phiếu thu cũ"

    def __str__(self):
        return self.code

    def get_absolute_url(self):
        return reverse("tradein:booked", args=[self.code])

    @property
    def is_rejected(self):
        return any(r.get("reject") for r in self.results)

    @property
    def total_credit(self):
        return self.offer_price + (self.bonus if self.new_variant_id else 0)

    @property
    def status_tone(self):
        return {"pending": "warn", "quoted": "info", "collected": "ok", "declined": "neutral", "cancelled": "danger"}[self.status]
