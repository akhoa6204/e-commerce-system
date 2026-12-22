from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.recommendations import services as recommend
from apps.recommendations.models import ProductEvent
from apps.recommendations.search import search as search_products
from apps.recommendations.tracking import record, record_search

from .filters import ListingFilter
from .models import Category, OptionColor, Product, ProductSlugRedirect

PAGE_SIZE = 24
SUGGEST_COUNT = 6


def home(request):
    products = Product.objects.visible().for_cards().with_price()
    categories = Category.objects.filter(is_active=True).order_by("order")
    sale_tab = request.GET.get("gia-tot", "")
    deals = products.filter(options__colors__compare_price__gt=0).distinct()
    if sale_tab:
        deals = deals.filter(category__slug=sale_tab)
    context = {
        "hero": products.filter(is_featured=True).order_by("-sold_count")[:3],
        "categories": categories,
        "deals": deals.order_by("-is_featured", "-sold_count")[:4],
        "deal_tabs": categories[:4],
        "sale_tab": sale_tab,
        "bestsellers": products.order_by("-sold_count")[:4],
        "laptop_category": categories.filter(slug="laptop").first(),
        "brands": _home_brands(),
        "for_you": recommend.for_you(request),
    }
    context.update(_home_extras(request))
    if request.headers.get("HX-Request") and request.GET.get("gia-tot") is not None:
        return render(request, "catalog/partials/deal_grid.html", context)
    return render(request, "catalog/home.html", context)


def _home_brands():
    from .models import Brand

    return Brand.objects.filter(is_active=True, show_on_home=True, products__is_active=True).distinct()[:9]


def _home_extras(request):
    """Nội dung trang chủ đến từ app khác (banner khuyến mãi, tin tức) nếu đã cài."""
    extras = {}
    try:
        from apps.promotions.services import home_placements

        extras.update(home_placements())
    except ImportError:
        pass
    try:
        from apps.news.services import home_posts

        extras["home_posts"] = home_posts()
    except ImportError:
        pass
    return extras


def _search_text(request):
    return (request.GET.get("q") or "").replace("\0", "").strip()  # PostgreSQL không nhận ký tự \\0


def _quick_filters(category, flt):
    """Hai dãy nút đầu trang danh mục: nhu cầu và thương hiệu."""
    tags = flt.quick_options("nhu-cau", category.tags.all())
    return {"quick_filters": True, "quick_tags": tags, "all_tags_url": flt.url_with("nhu-cau", []),
            "any_tag": any(t["checked"] for t in tags),
            "quick_brands": flt.quick_options("hang", category.brands.filter(is_active=True)[:8])}


def _listing(request, base_qs, category=None, template="catalog/category.html", extra=None):
    search_base = base_qs.with_price()
    q = _search_text(request)
    found = search_products(search_base, q, skip=request.GET.getlist("bo"), category=category) if q else None
    if found:  # tìm trước, lọc sau: sidebar đếm trên kết quả tìm được
        search_base = search_base.filter(pk__in=found.ids)
    flt = ListingFilter(request.GET, category=category, found=found)
    qs = flt.apply(search_base)
    brand_opts = flt.brand_options(search_base)
    price_opts = flt.price_options(search_base)
    tag_opts = flt.tag_options(search_base)
    spec_opts = flt.spec_options(search_base)
    page = Paginator(qs.for_cards(), PAGE_SIZE).get_page(request.GET.get("page"))
    if q and not category and page.paginator.count and not request.headers.get("HX-Request"):
        record_search(request, q)
    context = {
        "category": category,
        "page_obj": page,
        "products": page.object_list,
        "total": page.paginator.count,
        "brand_opts": brand_opts,
        "price_opts": price_opts,
        "tag_opts": tag_opts,
        "spec_opts": spec_opts,
        "chips": flt.chips(brand_opts, price_opts, tag_opts, spec_opts),
        **(_quick_filters(category, flt) if category else {}),
        "is_htmx": bool(request.headers.get("HX-Request")),
        "sorts": flt.sorts(),
        "sort": flt.sort,
        "skipped": request.GET.getlist("bo"),
        "q": q,
        **(extra or {}),
    }
    if request.headers.get("HX-Request"):
        return render(request, "catalog/partials/listing_results.html", context)
    return render(request, template, context)


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug, is_active=True)
    base = Product.objects.visible().filter(category=category)
    return _listing(request, base, category=category, extra={
        "breadcrumbs": [("Trang chủ", "/"), (category.name, None)],
        "category_total": base.count(),
        "category_banners": _category_banners(category),
    })


def _category_banners(category):
    try:
        from apps.promotions.services import category_banners
    except ImportError:
        return {}
    return category_banners(category)


def search(request):
    base = Product.objects.visible()
    return _listing(request, base, template="catalog/search.html",
                    extra={"breadcrumbs": [("Trang chủ", "/"), ("Tìm kiếm", None)]})


def search_suggest(request):
    """Bảng dưới ô tìm kiếm ở đầu trang: chưa gõ thì hiện xu hướng và gợi ý, đang gõ thì hiện sản phẩm khớp."""
    q = _search_text(request)
    if q:
        found = search_products(Product.objects.visible().with_price(), q, typing=True)
        products = Product.objects.filter(pk__in=found.ids[:SUGGEST_COUNT]).for_cards().order_by(found.order())
        context = {"q": q, "products": products}
    else:
        for_you = recommend.for_you(request, limit=SUGGEST_COUNT * 2)
        products = for_you or recommend.best_sellers(SUGGEST_COUNT * 2)
        context = {"trending": recommend.trending_searches(), "personal": bool(for_you),
                   "pages": [products[i:i + SUGGEST_COUNT] for i in range(0, len(products), SUGGEST_COUNT)]}
    return render(request, "catalog/partials/search_panel.html", context)


def product_detail(request, category_slug, slug):
    product = Product.objects.visible().select_related("category", "brand").filter(slug=slug).first()
    if not product:
        old = ProductSlugRedirect.objects.select_related("product__category").filter(slug=slug).first()
        if old and old.product.is_active:
            return redirect(old.product.get_absolute_url(), permanent=True)
        raise Http404
    if product.category.slug != category_slug:
        return redirect(product.get_absolute_url(), permanent=True)

    options = list(product.options.filter(is_active=True).prefetch_related("colors__images"))
    variants = [v for o in options for v in o.colors.all() if v.is_active]
    if not variants:
        raise Http404
    current = None
    opt_slug, color_slug = request.GET.get("phien-ban"), request.GET.get("mau")
    if opt_slug:
        current = next((v for v in variants if v.option.slug == opt_slug and (not color_slug or v.slug == color_slug)), None)
    current = current or product.default_variant or variants[0]

    general_images = [i.image.url for i in product.images.filter(variant__isnull=True)]
    variant_data = [{
        "id": v.pk, "option": v.option.slug, "optionName": v.option.name, "color": v.slug, "colorName": v.color,
        "hex": v.color_hex, "sku": v.sku, "price": int(v.price), "compare": int(v.compare_price or 0), "stock": v.stock,
        "images": [i.image.url for i in v.images.all()] or general_images,
    } for v in variants]
    option_data = [{"slug": o.slug, "name": o.name, "minPrice": int(min((c.price for c in o.colors.all() if c.is_active), default=0))}
                   for o in options if any(c.is_active for c in o.colors.all())]

    related = recommend.similar_products(product, user=request.user)
    record(request, product, ProductEvent.Kind.VIEW)
    context = {
        "product": product,
        "current": current,
        "variant_data": variant_data,
        "option_data": option_data,
        "general_images": general_images,
        "spec_groups": product.spec_groups(current.option),
        "related": related,
        "breadcrumbs": [("Trang chủ", "/"), (product.category.name, product.category.get_absolute_url()),
                        (product.brand.name, f"{product.category.get_absolute_url()}?hang={product.brand.slug}"), (product.name, None)],
    }
    try:
        from apps.promotions.services import product_perks

        context["promo_perks"] = product_perks(product, request.user)
    except ImportError:
        pass
    try:
        from apps.news.services import product_posts

        context["product_posts"] = product_posts(product)
    except ImportError:
        pass
    try:
        from apps.reviews.services import product_review_context

        context.update(product_review_context(request, product))
    except ImportError:
        pass
    return render(request, "catalog/product_detail.html", context)
