import secrets

from django.contrib.auth.hashers import check_password, make_password
from django.core import signing
from django.urls import reverse
from django.utils import timezone

from apps.core.emails import absolute_url, send_email

from .models import PasswordResetCode, User

VERIFY_SALT = "accounts.verify-email"
RESET_CODE_MINUTES = 5


def mask_email(email: str) -> str:
    name, _, domain = email.partition("@")
    return f"{name[:1]}{'•' * max(3, len(name) - 1)}@{domain}"


def make_verify_token(user: User) -> str:
    return signing.dumps({"uid": user.pk, "email": user.email}, salt=VERIFY_SALT)


def read_verify_token(token: str, max_age=60 * 60 * 24):
    try:
        data = signing.loads(token, salt=VERIFY_SALT, max_age=max_age)
    except signing.BadSignature:
        return None
    return User.objects.filter(pk=data.get("uid"), email=data.get("email")).first()


def send_welcome_email(user: User):
    coupon = None
    try:
        from apps.promotions.services import welcome_coupon

        coupon = welcome_coupon()
    except ImportError:
        pass
    send_email(
        user.email,
        "Chào mừng bạn đến với Pixel House",
        "welcome",
        {
            "user": user,
            "masked_email": mask_email(user.email),
            "verify_url": absolute_url(reverse("accounts:verify_email", args=[make_verify_token(user)])),
            "coupon": coupon,
            "perks": [
                ("Theo dõi đơn hàng", "Xem trạng thái, huỷ đơn khi đơn chưa được xử lý."),
                ("Lưu địa chỉ và thông tin xuất hoá đơn", "Lần sau đặt hàng chỉ cần một bước."),
                ("Ưu đãi thành viên", "Mã giảm giá riêng và thông báo sớm các đợt sale."),
                ("Đánh giá sản phẩm đã mua", "Một lần cho cả đơn, kèm ảnh."),
            ],
        },
    )


def issue_reset_code(user: User) -> str:
    code = f"{secrets.randbelow(1_000_000):06d}"
    user.reset_codes.filter(used=False).update(used=True)
    PasswordResetCode.objects.create(
        user=user,
        code_hash=make_password(code),
        expires_at=timezone.now() + timezone.timedelta(minutes=RESET_CODE_MINUTES),
    )
    send_email(user.email, f"{code} là mã đặt lại mật khẩu Pixel House", "password_reset_code",
               {"code": code, "minutes": RESET_CODE_MINUTES})
    return code


def check_reset_code(user: User, code: str) -> bool:
    record = user.reset_codes.filter(used=False).first()
    if not record or not record.is_valid:
        return False
    if check_password(code, record.code_hash):
        return True
    record.attempts += 1
    record.save(update_fields=["attempts"])
    return False


def consume_reset_codes(user: User):
    user.reset_codes.filter(used=False).update(used=True)
