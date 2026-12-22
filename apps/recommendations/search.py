"""Tìm kiếm kết hợp: bộ lọc rút từ câu gõ, từ khoá (không dấu, chấp nhận gõ sai) và vector.

- Câu gõ khớp trọn mọi từ (tên máy, mã, nhu cầu): chỉ lấy các sản phẩm khớp, vector chỉ giúp xếp thứ tự.
- Không khớp trọn: gộp thứ hạng từ khoá khớp một phần với thứ hạng vector (Reciprocal Rank Fusion).
"""
import re
from dataclasses import dataclass, field
from difflib import get_close_matches

from django.db.models import Case, IntegerField, Q, Value, When
from django.utils.html import strip_tags
from pgvector.django import CosineDistance

from apps.catalog.models import Category, Option, Product, Tag

from .embeddings import embed_query
from .models import ProductEmbedding
from .query import clean, parse

RRF_K = 50
TYPO = 0.75  # độ giống tối thiểu để coi là gõ sai chính tả
VECTOR_LIMIT = 24
# Hai ngưỡng dưới đo bằng lệnh evaluate_search với multilingual-e5-small; đổi model thì phải đo lại.
VECTOR_MAX = 0.176  # khoảng cách xa hơn mức này coi như cửa hàng không bán ("tủ lạnh", "áo thun")
VECTOR_GAP = 0.015  # chỉ giữ sản phẩm kém sản phẩm giống nhất không quá mức này
PARTIAL_WEIGHT = 0.5  # từ khoá khớp một phần đáng tin kém hơn vector


@dataclass
class SearchResult:
    ids: list  # đã xếp theo độ phù hợp
    conditions: list = field(default_factory=list)  # [(khoá, nhãn)] điều kiện tự nhận ra, khách bỏ được

    def order(self):
        return Case(*[When(pk=pk, then=Value(i)) for i, pk in enumerate(self.ids)], default=Value(len(self.ids)),
                    output_field=IntegerField())


@dataclass
class _Document:
    pk: int
    title: str  # tên và mã
    text: str  # thêm hãng, danh mục, thông số tóm tắt, nhu cầu, phiên bản


def _documents(qs):
    """Chữ của từng sản phẩm, đã bỏ dấu, xếp theo lượt bán. Vài nghìn sản phẩm thì đọc thẳng mỗi lần tìm vẫn nhanh."""
    extra = {}
    for model, key in ((Tag, "products"), (Option, "product")):
        for pk, name in model.objects.filter(**{f"{key}__in": qs.order_by().values("pk")}).values_list(key, "name"):
            extra[pk] = f"{extra.get(pk, '')} {name}"
    rows = qs.order_by("-sold_count", "-pk").values_list("pk", "name", "code", "brand__name", "category__name", "subtitle")
    return [_Document(pk, clean(f"{name} {code}"), clean(" ".join([name, code, *rest, extra.get(pk, "")])))
            for pk, name, code, *rest in rows]


def _pattern(word, typing=False):
    """typing: từ khách đang gõ dở, chỉ cần khớp phần đầu.

    Số và từ ngắn phải khớp cả từ ("15" không khớp "150", "re" không khớp "redmi"); từ dài khớp phần đầu.
    """
    if typing:
        return re.compile(rf"\b{word}")
    if word.isdigit():
        return re.compile(rf"\b{word}(?!\d)")
    if len(word) <= 3 or any(c.isdigit() for c in word):
        return re.compile(rf"\b{word}\b")
    return re.compile(rf"\b{word}")


def _fix_typos(words, docs):
    """Từ không có trong bất kỳ sản phẩm nào được đổi sang từ gần giống nhất: ihpone -> iphone."""
    vocabulary = {w for d in docs for w in d.text.split() if len(w) >= 4 and w.isalpha()}
    fixed = []
    for word in words:
        if len(word) >= 4 and word.isalpha() and not any(v.startswith(word) for v in vocabulary):
            word = next(iter(get_close_matches(word, sorted(vocabulary), n=1, cutoff=TYPO)), word)
        fixed.append(word)
    return list(dict.fromkeys(fixed))


def _keyword_ids(qs, words, typing=False):
    """(khớp trọn, khớp một phần), xếp theo số từ khớp, số từ khớp trong tên, rồi tới lượt bán."""
    docs = _documents(qs)
    words = _fix_typos(words, docs)
    exact = [_pattern(w) for w in words]
    unfinished = [*exact[:-1], _pattern(words[-1], typing=True)]  # từ cuối có thể gõ dở: "iph", "samsung g"

    def hits(patterns, text):
        return sum(bool(p.search(text)) for p in patterns)

    # Lượt cuối là cách khớp dùng tiếp ở dưới nếu không có sản phẩm nào khớp trọn
    for patterns in [unfinished] if typing else [exact, unfinished]:
        found = sorted(((hits(patterns, d.text), hits(patterns, d.title), d.pk) for d in docs), key=lambda r: (-r[0], -r[1]))
        full = [pk for n, _, pk in found if n == len(patterns)]
        if full:
            return full, []
    # Mô tả có đủ các từ thì đáng tin hơn khớp một phần, nhưng vẫn để vector bổ sung
    descriptions = dict(qs.order_by().values_list("pk", "description"))
    full = [d.pk for d in docs if hits(patterns, f"{d.text} {clean(strip_tags(descriptions.get(d.pk, '')))}") == len(patterns)]
    if full:
        return [], full
    return [], [pk for n, _, pk in found if n * 2 >= len(patterns)]


def _vector_ids(qs, text, limit=VECTOR_LIMIT):
    if not text or not ProductEmbedding.objects.exists():
        return []
    vector = embed_query(text)
    if vector is None:
        return []
    rows = list(qs.filter(embedding__isnull=False).annotate(distance=CosineDistance("embedding__vector", vector))
                .order_by("distance", "-pk").values_list("pk", "distance")[:limit])
    return [pk for pk, d in rows if d <= min(rows[0][1] + VECTOR_GAP, VECTOR_MAX)]


def fuse(*rankings):
    """Reciprocal Rank Fusion: mỗi danh sách (trọng số, [id]) cộng trọng số / (50 + thứ hạng)."""
    scores = {}
    for weight, ranking in rankings:
        for rank, pk in enumerate(ranking, start=1):
            scores[pk] = scores.get(pk, 0) + weight / (RRF_K + rank)
    return sorted(scores, key=lambda pk: (-scores[pk], pk))


def _money_label(n):
    return f"{n / 1_000_000:g}".replace(".", ",") + " triệu" if n >= 1_000_000 else f"{n // 1000}.000đ"


def search(qs, q, skip=(), category=None, typing=False):
    """qs phải có min_price (Product.objects.with_price()). skip: điều kiện khách đã bỏ.

    typing: gợi ý khi đang gõ. Từ cuối có thể chưa gõ xong; mới gõ một từ thì chưa đủ nghĩa để so vector.
    """
    qs = Product.objects.filter(pk__in=qs.order_by().values("pk")).with_price()
    exact = Product.objects.filter(pk__in=qs.values("pk")).filter(Q(code__iexact=q.strip()) | Q(options__colors__sku__iexact=q.strip()))
    if ids := list(exact.order_by("pk").distinct().values_list("pk", flat=True)):  # gõ đúng mã sản phẩm hoặc SKU
        return SearchResult(ids)
    parsed = parse(q, skip, detect_category=category is None)
    conditions = []
    if parsed.category and (cat := Category.objects.filter(slug=parsed.category, is_active=True).first()):
        qs = qs.filter(category=cat)
        conditions.append(("danh-muc", cat.name))
    if parsed.price_min is not None or parsed.price_max is not None:
        if parsed.price_min is not None:
            qs = qs.filter(min_price__gte=parsed.price_min)
        if parsed.price_max is not None:
            qs = qs.filter(min_price__lte=parsed.price_max)
        lo, hi = (None if v is None else _money_label(v) for v in (parsed.price_min, parsed.price_max))
        conditions.append(("gia", f"{lo} – {hi}" if lo and hi else f"Dưới {hi}" if hi else f"Từ {lo}"))
    if not parsed.words:
        ids = list(qs.order_by("-is_featured", "-sold_count", "-pk").values_list("pk", flat=True))
        return SearchResult(ids if conditions or skip else [], conditions)
    full, partial = _keyword_ids(qs, parsed.words, typing)
    if full:
        return SearchResult(full, conditions)
    vector = [] if typing and len(parsed.words) < 2 else _vector_ids(qs, parsed.text)
    return SearchResult(fuse((PARTIAL_WEIGHT, partial), (1, vector)), conditions)
