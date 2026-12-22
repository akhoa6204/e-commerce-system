"""Nghiệp vụ đánh giá: quyền đánh giá theo đơn, lưu đánh giá, thống kê cho trang sản phẩm."""
from datetime import timedelta

from django import forms
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone

from .models import REVIEW_WINDOW_DAYS, Review, ReviewImage

MAX_IMAGES = 5
MAX_IMAGE_MB = 5
PAGE_SIZE = 5

FILTERS = [("", "Tất cả"), ("anh", "Có hình ảnh"), ("5", "5 sao"), ("4", "4 sao"), ("duoi-3", "3 sao trở xuống")]


# ---------- Theo đơn hàng ----------

def review_deadline(order):
    return order.delivered_at + timedelta(days=REVIEW_WINDOW_DAYS) if order.delivered_at else None


def days_left(order):
    deadline = review_deadline(order)
    return max((deadline - timezone.now()).days, 0) if deadline else 0


def pending_items(order):
    """Các dòng sản phẩm trong đơn chưa được đánh giá."""
    return [i for i in order.items.all() if i.variant_id and not _has_review(i)]


def _has_review(item):
    try:
        return item.review is not None
    except Review.DoesNotExist:
        return False


def is_reviewable(order):
    deadline = review_deadline(order)
    return (order.status == order.Status.DELIVERED and deadline is not None and timezone.now() <= deadline
            and not order.has_review)


def pending_orders(user):
    """Đơn đã giao, còn hạn và còn sản phẩm chưa đánh giá."""
    from apps.orders.models import Order

    since = timezone.now() - timedelta(days=REVIEW_WINDOW_DAYS)
    qs = (Order.objects.filter(user=user, status=Order.Status.DELIVERED, delivered_at__gte=since, has_review=False)
          .prefetch_related("items__review", "items__variant").order_by("-delivered_at"))
    result = []
    for order in qs:
        items = pending_items(order)
        if items:
            result.append({"order": order, "items": items, "days_left": days_left(order)})
    return result


def clean_images(files):
    if len(files) > MAX_IMAGES:
        raise ValidationError(f"Tối đa {MAX_IMAGES} ảnh cho mỗi sản phẩm.")
    field = forms.ImageField()
    for f in files:
        if f.size > MAX_IMAGE_MB * 1024 * 1024:
            raise ValidationError(f"Ảnh {f.name} lớn hơn {MAX_IMAGE_MB}MB.")
        field.clean(f)
    return files


def parse_order_reviews(order, post, files):
    """Đọc form đánh giá theo đơn. Trả về (entries, errors). Sản phẩm chưa chấm sao sẽ bỏ qua."""
    entries, errors = [], {}
    for item in pending_items(order):
        raw = post.get(f"rating_{item.pk}", "")
        if not raw:
            continue
        try:
            rating = int(raw)
            if not 1 <= rating <= 5:
                raise ValueError
        except ValueError:
            errors[item.pk] = "Số sao không hợp lệ."
            continue
        images = files.getlist(f"images_{item.pk}")
        try:
            clean_images(images)
        except ValidationError as e:
            errors[item.pk] = e.messages[0]
            continue
        entries.append({"item": item, "rating": rating, "content": post.get(f"content_{item.pk}", "").strip()[:2000],
                        "images": images})
    return entries, errors


@transaction.atomic
def save_order_reviews(order, user, entries):
    products = set()
    for e in entries:
        item = e["item"]
        review = Review.objects.create(user=user, product=item.variant.option.product, variant=item.variant,
                                       order_item=item, rating=e["rating"], content=e["content"])
        for i, f in enumerate(e["images"]):
            ReviewImage.objects.create(review=review, image=f, order=i)
        products.add(review.product)
    if not pending_items(order):
        order.has_review = True
        order.save(update_fields=["has_review"])
    for p in sorted(products, key=lambda p: p.pk):  # cùng thứ tự khóa với các đơn khác
        p.refresh_rating()
    return len(entries)


@transaction.atomic
def update_review(review, rating, content, new_images, remove_ids):
    review.rating, review.content = rating, content
    review.save(update_fields=["rating", "content", "updated_at"])
    review.images.filter(pk__in=remove_ids).delete()
    start = review.images.count()
    for i, f in enumerate(new_images):
        ReviewImage.objects.create(review=review, image=f, order=start + i)
    review.product.refresh_rating()


# ---------- Trang sản phẩm ----------

def filtered_reviews(product, key):
    qs = Review.objects.visible().filter(product=product).with_relations().select_related("order_item")
    if key == "anh":
        qs = qs.filter(images__isnull=False).distinct()
    elif key in ("5", "4"):
        qs = qs.filter(rating=int(key))
    elif key == "duoi-3":
        qs = qs.filter(rating__lte=3)
    return qs


def summary(product):
    qs = Review.objects.visible().filter(product=product)
    agg = qs.aggregate(total=Count("id"), with_images=Count("id", filter=Q(images__isnull=False), distinct=True),
                       **{f"s{n}": Count("id", filter=Q(rating=n)) for n in range(1, 6)})
    total = agg["total"]
    dist = [{"star": n, "count": agg[f"s{n}"], "pct": round(agg[f"s{n}"] * 100 / total) if total else 0} for n in range(5, 0, -1)]
    counts = {"": total, "anh": agg["with_images"], "5": agg["s5"], "4": agg["s4"],
              "duoi-3": agg["s1"] + agg["s2"] + agg["s3"]}
    return {"total": total, "avg": product.rating_avg, "dist": dist,
            "filters": [{"key": k, "label": label, "count": counts[k]} for k, label in FILTERS]}


def write_review_url(user, product):
    """Đường dẫn tới đơn còn có thể đánh giá sản phẩm này, nếu có."""
    if not user.is_authenticated:
        return None
    for entry in pending_orders(user):
        if any(i.variant.option.product_id == product.pk for i in entry["items"]):
            return reverse("reviews:order", args=[entry["order"].code])
    return None


def review_page(product, key, page):
    return Paginator(filtered_reviews(product, key), PAGE_SIZE).get_page(page)


def product_review_context(request, product):
    return {
        "review_section": True,
        "review_summary": summary(product),
        "review_page": review_page(product, "", 1),
        "review_filter": "",
        "write_review_url": write_review_url(request.user, product),
    }
