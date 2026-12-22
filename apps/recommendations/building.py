"""Tính lại vector sản phẩm và cặp mua cùng. Chạy định kỳ bằng lệnh build_recommendations."""
from collections import Counter
from itertools import combinations
from math import sqrt

from django.conf import settings
from django.db import transaction

from apps.catalog.models import Product

from .embeddings import embed_passages, product_text, text_hash
from .models import ProductEmbedding, ProductPair

MIN_PAIR_ORDERS = 3
BATCH = 32


def build_embeddings(force=False):
    """Chỉ tính cho sản phẩm mới hoặc vừa đổi nội dung. Trả về số vector đã tính."""
    model = settings.EMBEDDING["MODEL"]
    current = {} if force else {pk: h for pk, h, m in ProductEmbedding.objects.values_list("product_id", "text_hash", "model") if m == model}
    todo = []
    for p in Product.objects.select_related("category", "brand").prefetch_related("tags", "specs"):
        text = product_text(p)
        digest = text_hash(text)
        if current.get(p.pk) != digest:
            todo.append((p.pk, text, digest))
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        for (pk, _, digest), vector in zip(batch, embed_passages([t for _, t, _ in batch])):
            ProductEmbedding.objects.update_or_create(product_id=pk, defaults={"model": model, "text_hash": digest, "vector": vector})
    return len(todo)


@transaction.atomic
def build_pairs():
    """Cặp sản phẩm nằm chung ít nhất 3 đơn không bị huỷ. Điểm = số đơn chung / căn(số đơn A × số đơn B)."""
    from apps.orders.models import Order, OrderItem

    baskets = {}
    rows = (OrderItem.objects.filter(variant__isnull=False).exclude(order__status=Order.Status.CANCELLED)
            .values_list("order_id", "variant__option__product_id"))
    for order_id, product_id in rows:
        baskets.setdefault(order_id, set()).add(product_id)
    single = Counter(p for b in baskets.values() for p in b)
    together = Counter(pair for b in baskets.values() for pair in combinations(sorted(b), 2))
    pairs = []
    for (a, b), n in together.items():
        if n >= MIN_PAIR_ORDERS:
            score = n / sqrt(single[a] * single[b])
            pairs += [ProductPair(product_id=a, other_id=b, orders=n, score=score),
                      ProductPair(product_id=b, other_id=a, orders=n, score=score)]
    ProductPair.objects.all().delete()
    ProductPair.objects.bulk_create(pairs)
    return len(pairs) // 2
