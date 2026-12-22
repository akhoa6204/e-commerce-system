"""Khu quản trị sản phẩm, danh mục và hãng."""
import csv
import json

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Max, Min, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.orders.staff_views import staff_required

from . import editing
from .models import Brand, Category, OptionColor, Product
from .staff_forms import BrandForm, CategoryForm, ProductForm

STOCK_FILTERS = [("", "Tồn kho: Tất cả"), ("con", "Còn hàng"), ("sap-het", "Sắp hết"), ("het", "Hết hàng")]
STATUS_FILTERS = [("", "Trạng thái: Tất cả"), ("dang-ban", "Đang bán"), ("an", "Đang ẩn")]
SORTS = [("", "Sắp xếp: Mới cập nhật"), ("ten", "Tên A–Z"), ("gia", "Giá thấp → cao"), ("gia-giam", "Giá cao → thấp"),
         ("ton", "Tồn kho ít nhất"), ("ban-chay", "Bán chạy")]
SORT_FIELDS = {"": "-updated_at", "ten": "name", "gia": "min_price", "gia-giam": F("min_price").desc(nulls_last=True), "ton": "total_stock", "ban-chay": "-sold_count"}


def _active_colors(prefix="options__colors__"):
    return Q(**{f"{prefix}is_active": True, "options__is_active": True})


def product_queryset():
    active = _active_colors()
    return (Product.objects.select_related("category", "brand").prefetch_related("images")
            .annotate(min_price=Min("options__colors__price", filter=active), max_price=Max("options__colors__price", filter=active),
                      total_stock=Sum("options__colors__stock", filter=active),
                      n_options=Count("options", filter=Q(options__is_active=True), distinct=True),
                      n_variants=Count("options__colors", filter=active, distinct=True),
                      n_colors=Count("options__colors__color", filter=active, distinct=True),
                      n_low=Count("options__colors", filter=active & Q(options__colors__stock__lt=editing.LOW_STOCK), distinct=True)))


@staff_required
def product_list(request):
    p = request.GET
    qs = product_queryset()
    if p.get("q"):
        q = p["q"].strip()
        qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(options__colors__sku__icontains=q)).distinct()
    if p.get("hang"):
        qs = qs.filter(brand__slug=p["hang"])
    if p.get("ton") == "con":
        qs = qs.filter(total_stock__gt=0)
    elif p.get("ton") == "sap-het":
        qs = qs.filter(n_low__gt=0)
    elif p.get("ton") == "het":
        qs = qs.filter(Q(total_stock=0) | Q(total_stock__isnull=True))
    if p.get("tt") == "dang-ban":
        qs = qs.filter(is_active=True)
    elif p.get("tt") == "an":
        qs = qs.filter(is_active=False)
    counts = dict(Product.objects.filter(pk__in=qs.values("pk")).values("category__slug").annotate(n=Count("id")).values_list("category__slug", "n"))
    tabs = [("", "Tất cả", sum(counts.values()))] + [
        (c.slug, c.name, counts.get(c.slug, 0)) for c in Category.objects.order_by("order", "name")]
    cat = p.get("danh-muc", "")
    if cat:
        qs = qs.filter(category__slug=cat)
    qs = qs.order_by(SORT_FIELDS.get(p.get("sap-xep", ""), "-updated_at"), "-id")
    page = Paginator(qs, 20).get_page(p.get("page"))
    return render(request, "catalog/staff/product_list.html", {
        "page": page, "tabs": tabs, "cat": cat, "params": p, "brands": Brand.objects.order_by("name"),
        "stock_filters": STOCK_FILTERS, "status_filters": STATUS_FILTERS, "sorts": SORTS,
        "has_filters": any(p.get(k) for k in ("q", "hang", "ton", "tt")),
    })


@staff_required
@require_POST
def product_bulk(request):
    ids = request.POST.getlist("ids")
    action = request.POST.get("action")
    if ids and action in ("show", "hide"):
        n = Product.objects.filter(pk__in=ids).update(is_active=action == "show", updated_at=timezone.now())
        messages.success(request, f"Đã {'hiện' if action == 'show' else 'ẩn'} {n} sản phẩm.")
    return redirect(request.POST.get("next") or "staff_catalog:products")


def _product_context(form, product, variants_json, category=None):
    category = category or (form["category"].value() and Category.objects.filter(pk=form["category"].value()).first()) or (product.category if product.pk else None)
    spec_rows, spec_extra = editing.spec_rows(product, category)
    stats = {}
    if product.pk:
        stats = product_queryset().filter(pk=product.pk).values("n_options", "n_variants", "total_stock").first()
    return {
        "form": form, "product": product, "variants_json": variants_json, "category": category,
        "spec_rows": spec_rows, "spec_extra": spec_extra, "stats": stats,
        "tags": category.tags.all() if category else [], "picked_tags": set(product.tags.values_list("pk", flat=True)) if product.pk else set(),
        "images": list(product.images.select_related("variant__option")) if product.pk else [],
        "variant_choices": OptionColor.objects.filter(option__product=product, is_active=True).select_related("option") if product.pk else [],
        "images_json": json.dumps([{"id": i.pk} for i in product.images.all()]) if product.pk else "[]",
    }


@staff_required
def product_edit(request, pk=None):
    product = get_object_or_404(Product, pk=pk) if pk else Product()
    old_slug = product.slug
    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)
        variants_raw = request.POST.get("variants", "[]")
        error = None
        try:
            variants = editing.parse_variants(variants_raw)
        except editing.VariantError as e:
            error = str(e)
        if form.is_valid() and not error:
            try:
                with transaction.atomic():
                    editing.lock_variants(product)
                    product = form.save()
                    editing.save_variants(product, variants)
                    editing.save_specs(product, request.POST)
                    editing.save_images(product, request.POST, request.FILES)
                    product.tags.set(product.category.tags.filter(pk__in=request.POST.getlist("tags")))
                    editing.remember_old_slug(product, old_slug)
            except editing.VariantError as e:
                error = str(e)
                if not pk:  # giao dịch đã rollback: sản phẩm mới chưa được tạo
                    product.pk = product.id = None
            else:
                messages.success(request, f"Đã lưu {product.name}.")
                return redirect("staff_catalog:product_edit", pk=product.pk)
        if error:
            messages.error(request, error)
        elif form.errors:
            messages.error(request, "Vui lòng kiểm tra lại các trường được đánh dấu.")
        product.slug = old_slug  # giữ link "Xem trên cửa hàng" đúng khi form lỗi
        try:
            json.loads(variants_raw)
        except ValueError:
            variants_raw = json.dumps(editing.variant_payload(product if product.pk else None))
        return render(request, "catalog/staff/product_edit.html", _product_context(form, product, variants_raw))
    form = ProductForm(instance=product, initial={} if pk else {"category": request.GET.get("danh-muc") and Category.objects.filter(slug=request.GET["danh-muc"]).first()})
    return render(request, "catalog/staff/product_edit.html", _product_context(form, product, json.dumps(editing.variant_payload(product))))


@staff_required
def product_category_fields(request):
    """htmx: đổi danh mục thì nạp lại phần thông số kỹ thuật và nhu cầu theo mẫu của danh mục mới."""
    product = Product.objects.filter(pk=request.GET.get("product") or 0).first() or Product()
    category = Category.objects.filter(pk=request.GET.get("category") or 0).first()
    spec_rows, spec_extra = editing.spec_rows(product, category)
    return render(request, "catalog/staff/partials/category_fields.html", {
        "category": category, "spec_rows": spec_rows, "spec_extra": spec_extra,
        "tags": category.tags.all() if category else [], "picked_tags": set(product.tags.values_list("pk", flat=True)) if product.pk else set()})


@staff_required
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if OptionColor.objects.filter(option__product=product, order_items__isnull=False).exists():
        product.is_active = False
        product.save(update_fields=["is_active", "updated_at"])
        messages.info(request, f"{product.name} đã có đơn hàng nên được ẩn khỏi cửa hàng thay vì xoá.")
        return redirect("staff_catalog:product_edit", pk=pk)
    name = product.name
    product.delete()
    messages.success(request, f"Đã xoá {name}.")
    return redirect("staff_catalog:products")


@staff_required
def product_export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="gia-ton-kho-{timezone.localdate():%Y%m%d}.csv"'
    response.write("﻿")
    w = csv.writer(response)
    w.writerow(["SKU", "Giá bán", "Giá gốc", "Tồn kho", "Sản phẩm", "Phiên bản", "Màu"])
    for v in OptionColor.objects.filter(is_active=True, option__is_active=True).select_related("option__product").order_by("option__product__name", "option__order", "order"):
        w.writerow([v.sku, int(v.price), int(v.compare_price or 0) or "", v.stock, v.option.product.name, v.option.name, v.color])
    return response


@staff_required
def product_import(request):
    result = None
    if request.method == "POST" and request.FILES.get("file"):
        f = request.FILES["file"]
        if not f.name.lower().endswith(".csv"):
            messages.error(request, "Vui lòng chọn file .csv (trong Excel: Lưu thành → CSV UTF-8).")
        else:
            result = dict(zip(("updated", "missing", "errors"), editing.import_prices(f)))
            messages.success(request, f"Đã cập nhật {result['updated']} biến thể.")
    return render(request, "catalog/staff/product_import.html", {"result": result})


# ---- Danh mục ----

def _category_list():
    return Category.objects.annotate(n=Count("products")).order_by("order", "name")


@staff_required
def category_edit(request, pk=None):
    categories = _category_list()
    if pk is None and not request.path.endswith("/them/"):
        first = categories.first()
        if first:
            return redirect("staff_catalog:category_edit", pk=first.pk)
    category = get_object_or_404(Category, pk=pk) if pk else Category()
    form = CategoryForm(request.POST or None, request.FILES or None, instance=category)
    if request.method == "POST" and form.is_valid():
        if not category.pk:
            form.instance.order = (Category.objects.aggregate(m=Max("order"))["m"] or 0) + 1
        category = form.save()
        messages.success(request, f"Đã lưu danh mục {category.name}.")
        return redirect("staff_catalog:category_edit", pk=category.pk)
    return render(request, "catalog/staff/categories.html", {
        "categories": categories, "category": category, "form": form,
        "spec_json": request.POST.get("spec_template") or json.dumps(category.spec_template or []),
        "product_count": category.products.count() if category.pk else 0,
    })


@staff_required
@require_POST
def category_reorder(request):
    ids = [int(i) for i in request.POST.get("ids", "").split(",") if i.isdigit()]
    for i, pk in enumerate(ids):
        Category.objects.filter(pk=pk).update(order=i)
    return HttpResponse(status=204)


@staff_required
@require_POST
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if category.products.exists():
        messages.error(request, "Danh mục còn sản phẩm, hãy chuyển sản phẩm sang danh mục khác hoặc tắt hiển thị.")
        return redirect("staff_catalog:category_edit", pk=pk)
    category.delete()
    messages.success(request, "Đã xoá danh mục.")
    return redirect("staff_catalog:categories")


# ---- Hãng ----

@staff_required
def brand_list(request):
    p = request.GET
    brands = Brand.objects.annotate(n=Count("products", distinct=True)).prefetch_related("categories").order_by("order", "name")
    if p.get("q"):
        brands = brands.filter(name__icontains=p["q"].strip())
    if p.get("danh-muc"):
        brands = brands.filter(categories__slug=p["danh-muc"])
    if p.get("tt") == "hien":
        brands = brands.filter(is_active=True)
    elif p.get("tt") == "an":
        brands = brands.filter(is_active=False)
    adding = "them" in p
    brand = Brand() if adding else (Brand.objects.filter(pk=p.get("sua") or 0).first() or brands.first() or Brand())
    form = BrandForm(request.POST or None, request.FILES or None, instance=brand)
    if request.method == "POST" and form.is_valid():
        brand = form.save()
        messages.success(request, f"Đã lưu hãng {brand.name}.")
        return redirect(f"{request.path}?sua={brand.pk}")
    return render(request, "catalog/staff/brands.html", {
        "brands": brands, "brand": brand, "form": form, "params": p, "adding": adding or not brand.pk,
        "categories": Category.objects.order_by("order", "name"),
        "brand_count": brand.products.count() if brand.pk else 0,
        "picked_cats": {str(getattr(v, "pk", v)) for v in form["categories"].value() or []},
    })


@staff_required
@require_POST
def brand_delete(request, pk):
    brand = get_object_or_404(Brand, pk=pk)
    if brand.products.exists():
        messages.error(request, "Hãng còn sản phẩm nên không xoá được. Bạn có thể tắt hiển thị.")
        return redirect(f"/quan-tri/hang/?sua={pk}")
    brand.delete()
    messages.success(request, "Đã xoá hãng.")
    return redirect("staff_catalog:brands")
