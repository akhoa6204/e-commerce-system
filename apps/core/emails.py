"""Gửi email HTML từ template (bảng, CSS inline, rộng 600px) kèm bản text thuần."""
import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)


def absolute_url(path: str) -> str:
    if path.startswith("http"):
        return path
    return settings.SITE_URL.rstrip("/") + path


def render_email(template: str, context: dict) -> tuple[str, str]:
    from .models import store

    ctx = {"STORE": store().as_store(), "SITE_URL": settings.SITE_URL.rstrip("/"), **context}
    html = render_to_string(f"emails/{template}.html", ctx)
    text = "\n".join(line.strip() for line in strip_tags(html).splitlines() if line.strip())
    return html, text


def send_email(to, subject: str, template: str, context: dict | None = None, from_email=None, headers=None) -> bool:
    """Gửi một email. Trả về True nếu gửi thành công; lỗi SMTP chỉ ghi log, không làm hỏng request."""
    html, text = render_email(template, context or {})
    msg = EmailMultiAlternatives(
        subject=subject,
        body=text,
        from_email=from_email or settings.DEFAULT_FROM_EMAIL,
        to=[to] if isinstance(to, str) else list(to),
        headers=headers or {},
    )
    msg.attach_alternative(html, "text/html")
    try:
        msg.send()
        return True
    except Exception:  # noqa: BLE001
        logger.exception("Không gửi được email %s tới %s", template, to)
        return False
