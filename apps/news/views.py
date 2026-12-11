from django.core.paginator import Paginator
from django.db.models import F, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from . import services
from .content import render_product_blocks, with_toc
from .models import Post, PostCategory

PAGE_SIZE = 6


def index(request):
    categories = PostCategory.objects.filter(is_active=True, posts__in=Post.objects.published()).distinct()
    current = request.GET.get("chuyen-muc", "")
    tag = request.GET.get("the", "").strip()
    q = request.GET.get("q", "").strip()
    qs = Post.objects.published().for_cards()
    if current:
        qs = qs.filter(category__slug=current)
    if tag:
        qs = qs.filter(tags__icontains=tag)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(tags__icontains=q))
    featured = None
    if not (current or tag or q):
        featured = qs.filter(is_featured=True).first() or qs.first()
        if featured:
            qs = qs.exclude(pk=featured.pk)
    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get("trang"))
    if page.number > 1:
        featured = None
    ctx = {"categories": categories, "current": current, "tag": tag, "q": q, "featured": featured, "page": page,
           "popular": services.popular_posts(), "crumbs": [("Trang chủ", "/"), ("Tin tức", None)]}
    if request.headers.get("HX-Request"):
        return render(request, "news/partials/post_page.html", ctx)
    return render(request, "news/index.html", ctx)


def detail(request, slug):
    post = get_object_or_404(Post.objects.select_related("category", "author"), slug=slug)
    preview = request.user.is_authenticated and request.user.is_staff
    if not post.is_live and not preview:
        if post.status == Post.Status.HIDDEN:
            return redirect("news:index")  # Bài đã ẩn: link cũ đưa khách về trang Tin tức
        raise Http404
    if post.is_live:
        Post.objects.filter(pk=post.pk).update(view_count=F("view_count") + 1)
    html, toc = with_toc(post.content)
    html = render_product_blocks(html)
    products = list(post.products.all().visible().for_cards()[:1])
    return render(request, "news/detail.html", {
        "post": post, "content": html, "toc": toc, "side_product": products[0] if products else None,
        "related": services.related_posts(post), "is_preview": not post.is_live,
        "crumbs": [("Trang chủ", "/"), ("Tin tức", "/tin-tuc/"), (post.category.name, f"/tin-tuc/?chuyen-muc={post.category.slug}")],
    })
