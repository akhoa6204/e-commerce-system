"""Cấu hình Django cho Pixel House. Giá trị nhạy cảm đọc từ biến môi trường (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env(key, default=None):
    return os.environ.get(key, default)


def env_bool(key, default=False):
    return str(env(key, "1" if default else "0")).lower() in {"1", "true", "yes", "on"}


SECRET_KEY = env("DJANGO_SECRET_KEY", "django-insecure-dev-only-change-me")
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = [h.strip() for h in env("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in env("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
SITE_URL = env("SITE_URL", "http://127.0.0.1:8000")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "django_cotton",
    "cloudinary_storage",
    "cloudinary",
    # Ứng dụng của dự án
    "apps.core",
    "apps.accounts",
    "apps.catalog",
    "apps.dashboard",
    "apps.cart",
    "apps.orders",
    "apps.payments",
    "apps.reviews",
    "apps.promotions",
    "apps.news",
    "apps.tradein",
    "apps.marketing",
    "apps.recommendations",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "apps.cart.middleware.RememberSessionKeyMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "apps.core.middleware.MaintenanceMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.site",
                "apps.dashboard.context_processors.staff_badges",
                "apps.cart.context_processors.cart",
                "apps.news.context_processors.news",
            ],
            "builtins": ["apps.core.templatetags.ui"],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        # Mặc định khớp với docker-compose.yml. Các đoạn "đọc rồi ghi" (tồn kho, lượt dùng mã, trạng thái đơn)
        # phải tự khóa dòng bằng select_for_update, xem apps/orders/services.py.
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "pixelhouse"),
        "USER": env("POSTGRES_USER", "pixelhouse"),
        "PASSWORD": env("POSTGRES_PASSWORD", "pixelhouse"),
        "HOST": env("POSTGRES_HOST", "127.0.0.1"),
        "PORT": env("POSTGRES_PORT", "5432"),
    }
}

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["apps.accounts.backends.EmailOrPhoneBackend"]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "core:home"
LOGOUT_REDIRECT_URL = "core:home"

LANGUAGE_CODE = "vi"
TIME_ZONE = "Asia/Ho_Chi_Minh"
USE_I18N = True
USE_TZ = True
USE_THOUSAND_SEPARATOR = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Ảnh tải lên lưu trên Cloudinary khi có khoá; không có khoá thì lưu ở thư mục media/ (máy dev).
CLOUDINARY_STORAGE = {
    "CLOUD_NAME": env("CLOUDINARY_CLOUD_NAME", ""),
    "API_KEY": env("CLOUDINARY_API_KEY", ""),
    "API_SECRET": env("CLOUDINARY_API_SECRET", ""),
    "PREFIX": env("CLOUDINARY_FOLDER", "pixelhouse"),
}
USE_CLOUDINARY = all(CLOUDINARY_STORAGE[k] for k in ("CLOUD_NAME", "API_KEY", "API_SECRET"))
STORAGES = {
    "default": {
        "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage"
        if USE_CLOUDINARY
        else "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

MESSAGE_TAGS = {40: "error"}

# Email
if env("EMAIL_HOST"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = env("EMAIL_HOST")
    EMAIL_PORT = int(env("EMAIL_PORT", "587"))
    EMAIL_USE_TLS = True
    EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "Pixel House <no-reply@pixelhouse.vn>")
# Email khuyến mãi nên gửi từ địa chỉ/tên miền phụ riêng để không ảnh hưởng email đơn hàng
MARKETING_FROM_EMAIL = env("MARKETING_FROM_EMAIL", DEFAULT_FROM_EMAIL)
MARKETING_REPLY_TO = env("MARKETING_REPLY_TO", "")

# Thông tin cửa hàng hiển thị ở header/footer
STORE = {
    "name": "Pixel House",
    "hotline": env("STORE_HOTLINE", "1900 0000"),
    "email": env("STORE_EMAIL", "hotro@pixelhouse.vn"),
    "address": env("STORE_ADDRESS", "Cửa hàng Pixel House"),
    "free_ship_threshold": 500_000,
    # Cửa hàng cho phép nhận hàng tại chỗ: (tỉnh/thành, địa chỉ)
    "pickup_stores": [
        ("TP. Hồ Chí Minh", "Pixel House Quận 1 · 12 Nguyễn Trãi, P. Bến Thành"),
        ("TP. Hồ Chí Minh", "Pixel House Quận 7 · 88 Nguyễn Thị Thập, P. Tân Phú"),
        ("Hà Nội", "Pixel House Hoàn Kiếm · 25 Tràng Tiền"),
    ],
}

# Model đổi chữ thành vector cho tìm kiếm và gợi ý. Lệnh build_recommendations tải model về CACHE_DIR.
EMBEDDING = {
    "MODEL": "intfloat/multilingual-e5-small",
    "REPO": "intfloat/multilingual-e5-small",
    "FILE": "onnx/model.onnx",
    "CACHE_DIR": BASE_DIR / ".cache" / "fastembed",
}

# SePay (chuyển khoản qua QR + webhook)
SEPAY = {
    "BANK_CODE": env("SEPAY_BANK_CODE", "MBBank"),
    "ACCOUNT_NUMBER": env("SEPAY_ACCOUNT_NUMBER", ""),
    "ACCOUNT_NAME": env("SEPAY_ACCOUNT_NAME", ""),
    "WEBHOOK_API_KEY": env("SEPAY_WEBHOOK_API_KEY", ""),
    "ORDER_PREFIX": env("SEPAY_ORDER_PREFIX", "PH"),
    "PAYMENT_TIMEOUT_MINUTES": int(env("SEPAY_PAYMENT_TIMEOUT_MINUTES", "30")),
}
