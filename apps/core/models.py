from django.conf import settings
from django.db import models


class StoreSettings(models.Model):
    """Cài đặt cửa hàng do quản trị viên chỉnh (một bản ghi duy nhất)."""

    # Thông tin cửa hàng
    name = models.CharField("Tên cửa hàng", max_length=80, default="Pixel House")
    domain = models.CharField("Tên miền", max_length=120, blank=True)
    hotline = models.CharField("Hotline", max_length=30, blank=True)
    email = models.EmailField("Email hỗ trợ", blank=True)
    address = models.CharField("Địa chỉ", max_length=255, blank=True)
    tax_code = models.CharField("Mã số thuế", max_length=20, blank=True)
    opening_hours = models.CharField("Giờ mở cửa", max_length=80, blank=True, default="08:30 – 21:30 hằng ngày")

    # Hiển thị
    announcement_on = models.BooleanField("Thanh thông báo trên cùng", default=True)
    announcement_text = models.CharField("Nội dung thanh thông báo", max_length=160, blank=True,
                                         help_text="Để trống: “Miễn phí giao hàng cho đơn từ …”")
    maintenance = models.BooleanField("Chế độ bảo trì", default=False)

    # Thanh toán
    pay_bank = models.BooleanField("Chuyển khoản QR (SePay)", default=True)
    pay_cod = models.BooleanField("Thanh toán khi nhận hàng (COD)", default=True)
    cod_limit = models.DecimalField("Giới hạn COD mỗi đơn", max_digits=14, decimal_places=0, default=0,
                                    help_text="Đơn lớn hơn mức này chỉ chuyển khoản. 0: không giới hạn")

    # Hoá đơn
    company_invoice = models.BooleanField("Cho khách yêu cầu xuất hoá đơn công ty", default=True)
    invoice_series = models.CharField("Ký hiệu hoá đơn", max_length=20, blank=True)

    # Vận chuyển
    standard_fee = models.DecimalField("Phí giao tiêu chuẩn", max_digits=12, decimal_places=0, default=30_000)
    express_fee = models.DecimalField("Phí giao nhanh 2 giờ", max_digits=12, decimal_places=0, default=30_000)
    free_ship_threshold = models.DecimalField("Miễn phí giao từ", max_digits=14, decimal_places=0, default=500_000,
                                              help_text="Áp dụng cho giao tiêu chuẩn")

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = verbose_name_plural = "Cài đặt cửa hàng"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        s = settings.STORE
        obj, _ = cls.objects.get_or_create(pk=1, defaults={
            "name": s["name"], "hotline": s["hotline"], "email": s["email"], "address": s["address"],
            "free_ship_threshold": s["free_ship_threshold"],
        })
        return obj

    def as_store(self):
        """Gộp với settings.STORE: các mục chỉ có trong file cấu hình (cửa hàng nhận hàng…) giữ nguyên."""
        s = settings.STORE
        return {
            **s,
            "name": self.name or s["name"], "domain": self.domain, "hotline": self.hotline or s["hotline"],
            "email": self.email or s["email"], "address": self.address or s["address"], "tax_code": self.tax_code,
            "opening_hours": self.opening_hours, "free_ship_threshold": self.free_ship_threshold,
            "standard_fee": self.standard_fee, "express_fee": self.express_fee,
            "pay_cod": self.pay_cod, "pay_bank": self.pay_bank, "company_invoice": self.company_invoice,
            "announcement_on": self.announcement_on, "announcement_text": self.announcement_text,
        }


def store():
    return StoreSettings.load()
