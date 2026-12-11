from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

from .managers import UserManager


class User(AbstractUser):
    """Người dùng đăng nhập bằng email. Nhân viên cửa hàng có is_staff=True."""

    class Gender(models.TextChoices):
        MALE = "male", "Nam"
        FEMALE = "female", "Nữ"
        OTHER = "other", "Khác"

    username = None
    first_name = None
    last_name = None
    email = models.EmailField("Email", unique=True)
    full_name = models.CharField("Họ và tên", max_length=150)
    phone = models.CharField("Số điện thoại", max_length=20, blank=True)
    gender = models.CharField("Giới tính", max_length=10, choices=Gender.choices, blank=True)
    birthday = models.DateField("Ngày sinh", null=True, blank=True)
    staff_title = models.CharField("Chức danh", max_length=80, blank=True, help_text="Hiển thị ở khu quản trị")
    marketing_opt_in = models.BooleanField("Đồng ý nhận email khuyến mãi", default=False)
    email_verified = models.BooleanField("Đã xác minh email", default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        verbose_name = "Người dùng"
        verbose_name_plural = "Người dùng"

    def __str__(self):
        return self.full_name or self.email

    def get_full_name(self):
        return self.full_name or self.email

    def get_short_name(self):
        return (self.full_name or self.email).split()[-1]

    @property
    def default_address(self):
        return self.addresses.filter(is_default=True).first() or self.addresses.first()


class Address(models.Model):
    class Label(models.TextChoices):
        HOME = "home", "Nhà riêng"
        OFFICE = "office", "Công ty"
        OTHER = "other", "Khác"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    full_name = models.CharField("Người nhận", max_length=150)
    phone = models.CharField("Số điện thoại", max_length=20)
    street = models.CharField("Số nhà, tên đường", max_length=255)
    ward = models.CharField("Phường/Xã", max_length=120, blank=True)
    district = models.CharField("Quận/Huyện", max_length=120, blank=True)
    province = models.CharField("Tỉnh/Thành phố", max_length=120)
    label = models.CharField("Loại địa chỉ", max_length=10, choices=Label.choices, default=Label.HOME)
    is_default = models.BooleanField("Mặc định", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]
        verbose_name = "Địa chỉ"
        verbose_name_plural = "Sổ địa chỉ"

    def __str__(self):
        return self.full_text

    @property
    def full_text(self):
        return ", ".join(p for p in [self.street, self.ward, self.district, self.province] if p)

    def save(self, *args, **kwargs):
        if self.is_default or not self.user.addresses.exclude(pk=self.pk).exists():
            self.is_default = True
            self.user.addresses.exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)


class InvoiceProfile(models.Model):
    """Thông tin xuất hóa đơn VAT của khách."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="invoice_profiles")
    company_name = models.CharField("Tên công ty", max_length=255)
    tax_code = models.CharField("Mã số thuế", max_length=20)
    email = models.EmailField("Email nhận hóa đơn")
    address = models.CharField("Địa chỉ công ty", max_length=255)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-last_used_at", "-id"]
        verbose_name = "Thông tin xuất hóa đơn"
        verbose_name_plural = "Thông tin xuất hóa đơn"

    def __str__(self):
        return f"{self.company_name} ({self.tax_code})"


class PasswordResetCode(models.Model):
    """Mã OTP 6 số gửi qua email để đặt lại mật khẩu."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reset_codes")
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_valid(self):
        return not self.used and self.attempts < 5 and self.expires_at > timezone.now()
