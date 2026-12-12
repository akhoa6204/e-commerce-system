import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import OptionColor


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Chờ xác nhận"
        PROCESSING = "processing", "Đang xử lý"
        SHIPPING = "shipping", "Đang giao"
        DELIVERED = "delivered", "Đã giao"
        CANCELLED = "cancelled", "Đã hủy"

    class Channel(models.TextChoices):
        ONLINE = "online", "Website"
        POS = "pos", "Tại quầy"

    class Payment(models.TextChoices):
        COD = "cod", "Thanh toán khi nhận hàng (COD)"
        BANK = "bank", "Chuyển khoản ngân hàng"
        CASH = "cash", "Tiền mặt tại quầy"
        CARD = "card", "Quẹt thẻ"

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", "Chưa thanh toán"
        PAID = "paid", "Đã thanh toán"
        REFUNDED = "refunded", "Đã hoàn tiền"

    class Fulfillment(models.TextChoices):
        DELIVERY = "delivery", "Giao tận nơi"
        PICKUP = "pickup", "Nhận tại cửa hàng"

    class Speed(models.TextChoices):
        STANDARD = "standard", "Giao tiêu chuẩn"
        EXPRESS = "express", "Giao nhanh 2 giờ"

    uuid = models.UUIDField("UUID", default=uuid.uuid4, unique=True, editable=False)
    code = models.CharField("Mã đơn", max_length=32, unique=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders")
    channel = models.CharField("Kênh", max_length=10, choices=Channel.choices, default=Channel.ONLINE)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+", help_text="Nhân viên tạo đơn tại quầy")
    status = models.CharField("Trạng thái", max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)

    # Người nhận
    full_name = models.CharField("Họ và tên", max_length=150)
    phone = models.CharField("Số điện thoại", max_length=20)
    email = models.EmailField("Email", blank=True)

    # Nhận hàng
    fulfillment = models.CharField(max_length=10, choices=Fulfillment.choices, default=Fulfillment.DELIVERY)
    speed = models.CharField(max_length=10, choices=Speed.choices, default=Speed.STANDARD)
    address = models.CharField("Địa chỉ giao", max_length=255, blank=True)
    province = models.CharField("Tỉnh/Thành phố", max_length=120, blank=True)
    store = models.CharField("Cửa hàng nhận", max_length=255, blank=True)
    note = models.TextField("Ghi chú", blank=True)
    carrier = models.CharField("Đơn vị vận chuyển", max_length=60, blank=True)
    tracking_code = models.CharField("Mã vận đơn", max_length=60, blank=True)

    # Thanh toán
    payment_method = models.CharField("Thanh toán", max_length=10, choices=Payment.choices, default=Payment.COD)
    payment_status = models.CharField(max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID)
    payment_due_at = models.DateTimeField("Hạn chuyển khoản", null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    # Hóa đơn VAT
    need_invoice = models.BooleanField("Xuất hóa đơn VAT", default=False)
    invoice_type = models.CharField(max_length=10, choices=[("company", "Công ty"), ("personal", "Cá nhân")], blank=True)
    invoice_name = models.CharField("Tên công ty / cá nhân", max_length=255, blank=True)
    invoice_tax_code = models.CharField("Mã số thuế", max_length=20, blank=True)
    invoice_address = models.CharField("Địa chỉ", max_length=255, blank=True)
    invoice_email = models.EmailField("Email nhận hóa đơn", blank=True)
    invoice_issued_at = models.DateTimeField("Đã xuất hóa đơn lúc", null=True, blank=True)

    # Tiền
    subtotal = models.DecimalField("Tạm tính", max_digits=14, decimal_places=0, default=0)
    discount_total = models.DecimalField("Giảm giá", max_digits=14, decimal_places=0, default=0)
    shipping_fee = models.DecimalField("Phí vận chuyển", max_digits=14, decimal_places=0, default=0)
    total = models.DecimalField("Tổng thanh toán", max_digits=14, decimal_places=0, default=0)
    coupon_code = models.CharField("Mã giảm giá", max_length=40, blank=True)

    has_review = models.BooleanField(default=False)
    cancel_reason = models.CharField("Lý do hủy", max_length=255, blank=True)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    review_invited_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Đơn hàng"
        verbose_name_plural = "Đơn hàng"

    def __str__(self):
        return self.code

    def get_absolute_url(self):
        return reverse("orders:detail", args=[self.code])

    @staticmethod
    def build_code(pk, uid):
        """Mã đơn = id tự tăng + 4 ký tự đầu của UUID, vd PH-000123-7F3A.

        id do DB cấp nên không bao giờ trùng dù nhiều đơn tạo cùng lúc; phần UUID khiến
        mã không đoán được bằng cách đếm lần lượt."""
        return f"{settings.SEPAY['ORDER_PREFIX']}-{pk:06d}-{uid.hex[:4].upper()}"

    def save(self, *args, **kwargs):
        if self.code:
            return super().save(*args, **kwargs)
        # Chưa có id: lưu tạm bằng UUID (luôn duy nhất), rồi đổi sang mã chính thức theo id vừa cấp.
        self.code = self.uuid.hex
        super().save(*args, **kwargs)
        self.code = self.build_code(self.pk, self.uuid)
        type(self).objects.filter(pk=self.pk).update(code=self.code)

    @property
    def transfer_content(self):
        """Nội dung chuyển khoản: mã đơn bỏ dấu gạch (PH-000123-7F3A -> PH0001237F3A)."""
        return self.code.replace("-", "")

    @property
    def is_awaiting_transfer(self):
        return (self.payment_method == self.Payment.BANK and self.payment_status == self.PaymentStatus.UNPAID
                and self.status == self.Status.PENDING)

    @property
    def payment_tone(self):
        return {"paid": "ok", "refunded": "neutral"}.get(self.payment_status, "warn")

    @property
    def payment_short(self):
        return {"cod": "COD", "bank": "Chuyển khoản", "cash": "Tiền mặt", "card": "Quẹt thẻ"}[self.payment_method]

    @property
    def next_status(self):
        """Bước tiếp theo trong quy trình xử lý đơn: (trạng thái, nhãn nút)."""
        return {"pending": ("processing", "Xác nhận đơn"), "processing": ("shipping", "Giao cho vận chuyển"),
                "shipping": ("delivered", "Đã giao thành công")}.get(self.status)

    @property
    def can_cancel(self):
        return self.status in (self.Status.PENDING, self.Status.PROCESSING)

    @property
    def status_tone(self):
        return {"pending": "warn", "processing": "info", "shipping": "info", "delivered": "ok", "cancelled": "danger"}[self.status]

    @property
    def item_count(self):
        return sum(i.quantity for i in self.items.all())

    @property
    def can_review(self):
        from datetime import timedelta

        from django.utils import timezone

        return (self.status == self.Status.DELIVERED and not self.has_review and self.delivered_at is not None
                and timezone.now() <= self.delivered_at + timedelta(days=30))

    @property
    def timeline(self):
        """Các bước hiển thị trên thanh tiến trình đơn hàng."""
        steps = [("Đặt hàng", self.created_at), ("Đã xác nhận", self.confirmed_at),
                 ("Đang giao", self.shipped_at), ("Đã giao", self.delivered_at)]
        return [{"label": label, "at": at, "done": bool(at)} for label, at in steps]


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    variant = models.ForeignKey(OptionColor, null=True, blank=True, on_delete=models.SET_NULL, related_name="order_items")
    product_name = models.CharField(max_length=200)
    variant_label = models.CharField(max_length=200, blank=True)
    sku = models.CharField(max_length=60, blank=True)
    image_url = models.CharField(max_length=500, blank=True)
    unit_price = models.DecimalField(max_digits=14, decimal_places=0)
    compare_price = models.DecimalField(max_digits=14, decimal_places=0, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    @property
    def product(self):
        return self.variant.option.product if self.variant_id else None


class OrderAdjustment(models.Model):
    """Dòng giảm giá/phụ thu của đơn: mã giảm giá, ưu đãi mua kèm, thu cũ đổi mới..."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="adjustments")
    label = models.CharField(max_length=160)
    amount = models.DecimalField(max_digits=14, decimal_places=0, help_text="Số âm là giảm")
    kind = models.CharField(max_length=20, default="discount")
    ref = models.CharField(max_length=60, blank=True)


class OrderEvent(models.Model):
    """Lịch sử đơn hàng (đổi trạng thái, thanh toán, ghi chú nội bộ)."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    message = models.CharField(max_length=255)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    is_internal = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
