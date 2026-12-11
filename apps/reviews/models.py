from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.catalog.models import OptionColor, Product

REVIEW_WINDOW_DAYS = 30  # Số ngày sau khi giao hàng khách được đánh giá
EDIT_WINDOW_DAYS = 7  # Số ngày khách được sửa đánh giá sau khi gửi


class ReviewQuerySet(models.QuerySet):
    def visible(self):
        return self.filter(is_visible=True)

    def with_relations(self):
        return self.select_related("user", "variant__option", "product").prefetch_related("images")


class Review(models.Model):
    """Đánh giá của khách cho một sản phẩm trong đơn đã giao. Mỗi dòng sản phẩm của đơn đánh giá một lần."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    variant = models.ForeignKey(OptionColor, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviews")
    order_item = models.OneToOneField("orders.OrderItem", null=True, blank=True, on_delete=models.SET_NULL, related_name="review")
    rating = models.PositiveSmallIntegerField("Số sao", validators=[MinValueValidator(1), MaxValueValidator(5)])
    content = models.TextField("Nội dung", blank=True)
    is_visible = models.BooleanField("Hiển thị", default=True)
    reply = models.TextField("Phản hồi của cửa hàng", blank=True)
    replied_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    replied_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ReviewQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Đánh giá"
        verbose_name_plural = "Đánh giá"

    def __str__(self):
        return f"{self.product} · {self.rating}★"

    @property
    def variant_label(self):
        if self.order_item_id:
            return self.order_item.variant_label
        return self.variant.variant_label if self.variant_id else ""

    @property
    def order_code(self):
        return self.order_item.order.code if self.order_item_id else ""

    @property
    def editable_until(self):
        return self.created_at + timedelta(days=EDIT_WINDOW_DAYS)

    @property
    def can_edit(self):
        return timezone.now() <= self.editable_until


def review_image_path(instance, filename):
    return f"reviews/{timezone.now():%Y/%m}/{filename}"


class ReviewImage(models.Model):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to=review_image_path)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
