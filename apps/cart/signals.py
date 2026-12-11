from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .services import merge_session_cart


@receiver(user_logged_in)
def merge_cart_on_login(sender, request, user, **kwargs):
    # session_key cũ được lưu trước khi Django xoay vòng session khi đăng nhập
    key = getattr(request, "_cart_session_key", None) or request.session.session_key
    if key:
        merge_session_cart(key, user)
