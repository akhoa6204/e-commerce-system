"""Email marketing: nhóm người nhận, chiến dịch (khối nội dung dạng JSON), người nhận và theo dõi mở/bấm, huỷ nhận tin."""
import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.catalog.models import Brand, Category


class Segment(models.Model):
    """Nhóm người nhận theo điều kiện. Luôn chỉ gồm khách đã đồng ý nhận tin và chưa huỷ."""

    class Rule(models.TextChoices):
        SUBSCRIBERS = "subscribers", "Tất cả khách đăng ký nhận tin"
        RECENT_BUYERS = "recent_buyers", "Đã mua trong N ngày"
        BRAND_FANS = "brand_fans", "Đã mua sản phẩm của hãng"
        CATEGORY_BUYERS = "category_buyers", "Đã mua sản phẩm trong danh mục"
        OLD_DEVICE = "old_device", "Mua điện thoại đã lâu (gợi ý thu cũ đổi mới)"
        CART = "cart", "Còn hàng trong giỏ"
        NEVER_BOUGHT = "never_bought", "Đăng ký nhưng chưa mua"

    name = models.CharField("Tên nhóm", max_length=120)
    description = models.CharField("Mô tả", max_length=200, blank=True)
    rule = models.CharField("Điều kiện", max_length=20, choices=Rule.choices, default=Rule.SUBSCRIBERS)
    days = models.PositiveIntegerField("Số ngày", default=90, help_text="Dùng cho: đã mua trong N ngày, mua đã lâu")
    brand = models.ForeignKey(Brand, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Nhóm người nhận"
        verbose_name_plural = "Nhóm người nhận"

    def __str__(self):
        return self.name


class Suppression(models.Model):
    """Email không bao giờ gửi khuyến mãi nữa: khách huỷ nhận tin hoặc email bị trả lại."""

    class Reason(models.TextChoices):
        UNSUBSCRIBED = "unsubscribed", "Đã huỷ nhận tin"
        BOUNCED = "bounced", "Email bị trả lại"

    email = models.EmailField(unique=True)
    reason = models.CharField(max_length=20, choices=Reason.choices, default=Reason.UNSUBSCRIBED)
    campaign = models.ForeignKey("Campaign", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)


class Campaign(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Bản nháp"
        SCHEDULED = "scheduled", "Hẹn giờ"
        SENDING = "sending", "Đang gửi"
        PAUSED = "paused", "Tạm dừng"
        SENT = "sent", "Đã gửi"
        CANCELLED = "cancelled", "Đã huỷ"

    name = models.CharField("Tên chiến dịch (nội bộ)", max_length=160)
    subject = models.CharField("Tiêu đề email", max_length=150, blank=True)
    preheader = models.CharField("Dòng xem trước", max_length=150, blank=True)
    promotion = models.ForeignKey("promotions.Promotion", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                  verbose_name="Lấy nội dung từ chương trình")
    # [{"type": "banner", ...props}, ...] xem apps/marketing/blocks.py
    blocks = models.JSONField(default=list, blank=True)
    accent = models.CharField("Màu nhấn", max_length=7, default="#B42318")
    segments = models.ManyToManyField(Segment, blank=True, related_name="campaigns", verbose_name="Gửi đến")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    send_at = models.DateTimeField("Thời điểm gửi", null=True, blank=True)
    spread_minutes = models.PositiveSmallIntegerField("Gửi dần trong (phút)", default=30)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Chiến dịch email"
        verbose_name_plural = "Chiến dịch email"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("staff_marketing:edit", args=[self.pk])

    @property
    def status_tone(self):
        return {"draft": "neutral", "scheduled": "info", "sending": "warn", "paused": "outline", "sent": "ok", "cancelled": "danger"}[self.status]

    @property
    def is_editable(self):
        return self.status in (self.Status.DRAFT, self.Status.SCHEDULED)


class Recipient(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Chờ gửi"
        SENT = "sent", "Đã gửi"
        FAILED = "failed", "Lỗi"
        SKIPPED = "skipped", "Bỏ qua"

    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="recipients")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    email = models.EmailField()
    name = models.CharField(max_length=150, blank=True)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED, db_index=True)
    error = models.CharField(max_length=255, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    clicked_at = models.DateTimeField(null=True, blank=True)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [("campaign", "email")]
