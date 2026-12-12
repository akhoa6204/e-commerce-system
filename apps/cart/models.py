from django.conf import settings
from django.db import models

from apps.catalog.models import OptionColor


class Cart(models.Model):
    """Giỏ hàng: gắn với tài khoản, hoặc với session khi khách chưa đăng nhập."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="cart")
    session_key = models.CharField(max_length=64, blank=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    reminded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Giỏ hàng"
        verbose_name_plural = "Giỏ hàng"


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    variant = models.ForeignKey(OptionColor, on_delete=models.CASCADE, related_name="+")
    quantity = models.PositiveIntegerField(default=1)
    selected = models.BooleanField("Chọn để thanh toán", default=True)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-added_at"]
        unique_together = [("cart", "variant")]

    @property
    def unit_price(self):
        return self.variant.price

    @property
    def line_total(self):
        return self.variant.price * self.quantity

    @property
    def available(self):
        v = self.variant
        return v.is_active and v.option.is_active and v.option.product.is_active and (v.stock > 0 or v.option.product.allow_preorder)
