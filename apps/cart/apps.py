from django.apps import AppConfig


class CartConfig(AppConfig):
    name = "apps.cart"
    verbose_name = "Giỏ hàng"

    def ready(self):
        from . import signals  # noqa: F401
