"""Gợi ý sản phẩm: giống nội dung (vector), mua cùng (đơn hàng) và luật kèm độ bán chạy, cộng theo trọng số."""
from datetime import timedelta

from django.db.models import Count, Exists, Max, OuterRef, Q, Sum
from django.utils import timezone
from pgvector.django import CosineDistance

from apps.catalog.models import OptionColor, Product

from .models import ProductEmbedding, ProductPair, SearchTerm
from .query import clean
from .tracking import TERM_KEEP_DAYS, visitor_events

# Trọng số (giống nội dung, mua cùng, bán chạy) của từng vị trí
WEIGHTS = {"similar": (0.7, 0, 0.3), "similar_other": (1, 0, 0), "cart": (0, 0.5, 0.5), "home": (0.6, 0.1, 0.3)}
ACCESSORIES = {"phu-kien", "am-thanh"}  # danh mục đi kèm được với điện thoại, laptop, máy tính bảng
OTHER_CATEGORY = 0.4  # trang chủ: phần điểm còn lại của món thuộc danh mục khách chưa xem
PRICE_GAP = 0.4  # chênh giá quá mức này thì điểm giống nội dung giảm một nửa
RECENT_VIEWS = 10
BOUGHT_DAYS = 90
CANDIDATES = 100
TREND_VISITORS = 3  # ít nhất ngần này khách cùng tìm thì mới hiện công khai


def _available():
    """Sản phẩm đang bán và còn hàng (hoặc cho đặt trước)."""
    stock = OptionColor.objects.filter(option__product=OuterRef("pk"), option__is_active=True, is_active=True)
    return Product.objects.visible().filter(
        Q(Exists(stock.filter(stock__gt=0))) | Q(Exists(stock), allow_preorder=True)).with_price()


def _bought_recently(user):
    if not user or not user.is_authenticated:
        return set()
    from apps.orders.models import Order, OrderItem

    since = timezone.now() - timedelta(days=BOUGHT_DAYS)
    return set(OrderItem.objects.filter(order__user=user, order__created_at__gte=since, variant__isnull=False)
               .exclude(order__status=Order.Status.CANCELLED).values_list("variant__option__product_id", flat=True))


def _scale(scores):
    """Đưa điểm về 0–1 để cộng được với nhau."""
    if not scores:
        return {}
    lo, hi = min(scores.values()), max(scores.values())
    return {k: (v - lo) / (hi - lo) if hi > lo else 1.0 for k, v in scores.items()}


def _content_scores(candidates, seeds):
    """seeds: {sản phẩm: độ quan trọng}. Có vector thì so vector, chưa có thì so hãng, danh mục và nhu cầu."""
    vectors = dict(ProductEmbedding.objects.filter(product__in=seeds).values_list("product_id", "vector"))
    if vectors:
        weights = {p.pk: w for p, w in seeds.items() if p.pk in vectors}
        total = sum(weights.values())
        rows = [_as_list(vectors[pk]) for pk in weights]
        center = [sum(v[i] * w for v, w in zip(rows, weights.values())) / total for i in range(len(rows[0]))]
        found = (ProductEmbedding.objects.filter(product__in=candidates)
                 .annotate(d=CosineDistance("vector", center)).values_list("product_id", "d"))
        return _scale({pk: 1 - d for pk, d in found})
    scores = {}
    tags = {p.pk: {t.pk for t in p.tags.all()} for p in [*candidates, *seeds]}
    for c in candidates:
        scores[c.pk] = sum(w * ((c.category_id == s.category_id) + 0.5 * (c.brand_id == s.brand_id)
                                + len(tags[c.pk] & tags[s.pk]) / (len(tags[c.pk] | tags[s.pk]) or 1)) for s, w in seeds.items())
    return _scale(scores)


def _as_list(vector):
    return vector.to_list() if hasattr(vector, "to_list") else list(vector)


def _pair_scores(candidates, seed_ids):
    ids = [c.pk for c in candidates]
    return _scale_max(dict(ProductPair.objects.filter(product__in=seed_ids, other__in=ids)
                           .values_list("other").annotate(s=Sum("score"))))


def _scale_max(scores):
    top = max(scores.values(), default=0)
    return {k: v / top for k, v in scores.items()} if top else {}


def _rank(qs, weights, *, seeds=None, pair_ids=(), near_price=None, interest=None, limit=4):
    """near_price: giá của sản phẩm đang xem; món chênh giá quá PRICE_GAP bị giảm nửa điểm giống nội dung.

    interest: {danh mục: mức quan tâm}; danh mục khách ít xem bị giảm điểm để hàng bán chạy không lấn át.
    """
    candidates = list(qs.for_cards().prefetch_related("tags").order_by("-sold_count", "-pk")[:CANDIDATES])
    w_content, w_pair, w_popular = weights
    content = _content_scores(candidates, seeds) if seeds and w_content else {}
    pair = _pair_scores(candidates, pair_ids) if pair_ids and w_pair else {}
    popular = _scale_max({c.pk: c.sold_count for c in candidates})

    top_interest = max(interest.values()) if interest else 0

    def category_factor(c):
        if not top_interest:
            return 1
        return OTHER_CATEGORY + (1 - OTHER_CATEGORY) * interest.get(c.category_id, 0) / top_interest

    def score(c):
        far = near_price and abs(float(c.min_price) - near_price) > near_price * PRICE_GAP
        total = (w_content * content.get(c.pk, 0) * (0.5 if far else 1) + w_pair * pair.get(c.pk, 0)
                 + w_popular * popular.get(c.pk, 0))
        return total * category_factor(c)

    return sorted(candidates, key=lambda c: (-score(c), -c.pk))[:limit]


def similar_products(product, limit=4, user=None):
    """"Sản phẩm tương tự" ở trang chi tiết: cùng danh mục trước, thiếu thì lấy thêm danh mục khác."""
    product = Product.objects.with_price().select_related("category", "brand").prefetch_related("tags").get(pk=product.pk)
    base = _available().exclude(pk__in={product.pk} | _bought_recently(user))
    result = []
    # Ngoài danh mục thì chỉ xét độ giống nội dung, không thì hàng bán chạy nào cũng thành "tương tự"
    for qs, weights in ((base.filter(category=product.category_id), WEIGHTS["similar"]),
                        (base.exclude(category=product.category_id), WEIGHTS["similar_other"])):
        if len(result) < limit:
            result += _rank(qs, weights, seeds={product: 1}, near_price=float(product.min_price or 0),
                            limit=limit - len(result))
    return result


def bought_together(product_ids, limit=4, user=None):
    """"Thường được mua kèm" ở giỏ hàng: phụ kiện và âm thanh, cộng các món hay nằm chung đơn với hàng trong giỏ."""
    product_ids = set(product_ids)
    base = _available().filter(category__slug__in=ACCESSORIES).exclude(pk__in=product_ids | _bought_recently(user))
    return _rank(base, WEIGHTS["cart"], pair_ids=product_ids, limit=limit)


def for_you(request, limit=4, exclude=()):
    """"Gợi ý cho bạn" ở trang chủ, theo hàng khách vừa xem hoặc thêm giỏ. Khách mới trả về rỗng."""
    if request.user.is_authenticated and request.user.is_staff:
        return []
    seeds = {}
    events = visitor_events(request).select_related("product__category", "product__brand").prefetch_related("product__tags")
    for i, e in enumerate(events.order_by("-created_at")[:RECENT_VIEWS * 2]):
        if len(seeds) == RECENT_VIEWS and e.product not in seeds:
            continue
        # Mới xem nặng hơn; thêm giỏ nặng gấp đôi chỉ xem
        seeds[e.product] = seeds.get(e.product, 0) + (2 if e.kind == e.Kind.CART else 1) * 0.85 ** i
    if not seeds:
        return []
    interest = {}
    for p, weight in seeds.items():
        interest[p.category_id] = interest.get(p.category_id, 0) + weight
    seen = {p.pk for p in seeds}
    base = _available().exclude(pk__in=seen | set(exclude) | _bought_recently(request.user))
    return _rank(base, WEIGHTS["home"], seeds=seeds, pair_ids=seen, interest=interest, limit=limit)


def best_sellers(limit=4):
    return list(_available().for_cards().order_by("-sold_count", "-pk")[:limit])


def trending_searches(limit=6):
    """Câu nhiều khách tìm nhất gần đây; chưa đủ thì thêm sản phẩm bán chạy nhất của từng danh mục."""
    since = timezone.now() - timedelta(days=TERM_KEEP_DAYS)
    rows = (SearchTerm.objects.filter(created_at__gte=since).values("key")
            .annotate(visitors=Count("visitor", distinct=True), text=Max("text"))
            .filter(visitors__gte=TREND_VISITORS).order_by("-visitors", "key")[:limit])
    terms = {r["key"]: r["text"] for r in rows}
    if len(terms) < limit:
        seen = set()
        for category, name in _available().order_by("-sold_count", "-pk").values_list("category_id", "name"):
            if category not in seen:
                seen.add(category)
                terms.setdefault(clean(name), name)
    return list(terms.values())[:limit]
