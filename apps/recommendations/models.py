"""Dữ liệu cho tìm kiếm theo ngữ nghĩa và gợi ý sản phẩm."""
from django.conf import settings
from django.db import models
from django.utils import timezone
from pgvector.django import VectorField

from apps.catalog.models import Product

VECTOR_DIM = 384


class ProductEmbedding(models.Model):
    """Vector nội dung của sản phẩm. text_hash cho biết nội dung đã đổi hay chưa để khỏi tính lại."""

    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="embedding")
    model = models.CharField(max_length=120)
    text_hash = models.CharField(max_length=64)
    vector = VectorField(dimensions=VECTOR_DIM)
    updated_at = models.DateTimeField(auto_now=True)


class ProductEvent(models.Model):
    """Khách xem hoặc thêm sản phẩm vào giỏ. Lượt mua lấy từ đơn hàng nên không ghi ở đây."""

    class Kind(models.TextChoices):
        VIEW = "view", "Xem"
        CART = "cart", "Thêm giỏ"

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="events")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name="product_events")
    session_key = models.CharField(max_length=64, blank=True)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        indexes = [models.Index(fields=["user", "-created_at"]), models.Index(fields=["session_key", "-created_at"])]


class SearchTerm(models.Model):
    """Câu khách đã tìm và có kết quả, để tính "Xu hướng tìm kiếm". Mỗi khách chỉ tính một lần mỗi ngày cho một câu."""

    text = models.CharField(max_length=60)
    key = models.CharField("Câu đã bỏ dấu, để gộp các cách gõ", max_length=60)
    visitor = models.CharField(max_length=64)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        indexes = [models.Index(fields=["key", "-created_at"])]


class ProductPair(models.Model):
    """Hai sản phẩm hay nằm chung đơn. Lưu cả hai chiều để tra nhanh theo product."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="pairs")
    other = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="+")
    orders = models.PositiveIntegerField("Số đơn chung")
    score = models.FloatField("Độ gắn kết 0–1")

    class Meta:
        unique_together = [("product", "other")]
