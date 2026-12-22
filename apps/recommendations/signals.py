from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .models import ProductEvent, SearchTerm


@receiver(user_logged_in)
def keep_history_on_login(sender, request, user, **kwargs):
    """Lượt xem trước khi đăng nhập chuyển sang tài khoản (session_key cũ do RememberSessionKeyMiddleware giữ)."""
    key = getattr(request, "_cart_session_key", None)
    if key:
        ProductEvent.objects.filter(session_key=key, user__isnull=True).update(user=user, session_key="")
        SearchTerm.objects.filter(visitor=key).update(visitor=f"user:{user.pk}")
