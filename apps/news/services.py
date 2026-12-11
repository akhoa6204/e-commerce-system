from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from .models import NewsSettings, Post

HOME_COUNT = 3


def home_posts():
    """3 bài mới nhất, bài nổi bật đứng đầu. Ít hơn 3 bài thì ẩn cả khối."""
    if not NewsSettings.load().show_on_home:
        return []
    posts = list(Post.objects.published().for_cards().order_by("-is_featured", "-published_at")[:HOME_COUNT])
    return posts if len(posts) == HOME_COUNT else []


def product_posts(product, limit=3):
    """Bài gắn với sản phẩm; chưa có thì lấy bài cùng hãng hoặc cùng danh mục."""
    if not NewsSettings.load().show_on_product:
        return []
    base = Post.objects.published().for_cards()
    posts = list(base.filter(products=product)[:limit])
    if len(posts) < limit:
        more = base.exclude(pk__in=[p.pk for p in posts]).filter(
            Q(products__brand=product.brand_id) | Q(products__category=product.category_id)).distinct()
        posts += list(more[: limit - len(posts)])
    return posts


def popular_posts(days=7, limit=5):
    since = timezone.now() - timedelta(days=days)
    qs = Post.objects.published().for_cards()
    recent = list(qs.filter(published_at__gte=since).order_by("-view_count")[:limit])
    if len(recent) < limit:
        recent += list(qs.exclude(pk__in=[p.pk for p in recent]).order_by("-view_count")[: limit - len(recent)])
    return recent


def related_posts(post, limit=3):
    qs = Post.objects.published().for_cards().exclude(pk=post.pk)
    same = list(qs.filter(Q(products__in=post.products.all()) | Q(category=post.category_id)).distinct()[:limit])
    if len(same) < limit:
        same += list(qs.exclude(pk__in=[p.pk for p in same])[: limit - len(same)])
    return same
