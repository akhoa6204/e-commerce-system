from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrPhoneBackend(ModelBackend):
    """Cho phép đăng nhập bằng email hoặc số điện thoại."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        username = (username or kwargs.get("email") or "").strip()
        if not username or not password:
            return None
        User = get_user_model()
        user = User.objects.filter(Q(email__iexact=username) | Q(phone=username.replace(" ", ""))).first()
        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
