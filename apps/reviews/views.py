from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from apps.catalog.models import Product
from apps.orders.models import Order

from . import services
from .models import Review


@login_required
def my_reviews(request):
    tab = request.GET.get("tab", "cho")
    pending = services.pending_orders(request.user)
    done = Review.objects.filter(user=request.user).with_relations().select_related("order_item__order")
    tabs = [("cho", "Chờ đánh giá", sum(len(p["items"]) for p in pending)), ("da", "Đã đánh giá", done.count())]
    page = Paginator(done, 10).get_page(request.GET.get("trang")) if tab == "da" else None
    return render(request, "reviews/my_reviews.html", {"tab": tab, "tabs": tabs, "pending": pending, "page": page})


@login_required
def order_review(request, code):
    order = get_object_or_404(Order.objects.prefetch_related("items__review", "items__variant__option__product"),
                              code=code, user=request.user)
    if not services.is_reviewable(order):
        messages.info(request, "Đơn này đã được đánh giá hoặc đã hết hạn đánh giá.")
        return redirect(order.get_absolute_url())
    items = services.pending_items(order)
    errors = {}
    if request.method == "POST":
        entries, errors = services.parse_order_reviews(order, request.POST, request.FILES)
        if not errors and not entries:
            errors[None] = "Hãy chấm sao ít nhất một sản phẩm."
        if not errors:
            n = services.save_order_reviews(order, request.user, entries)
            messages.success(request, f"Cảm ơn bạn đã đánh giá {n} sản phẩm!")
            return redirect("reviews:mine")
    return render(request, "reviews/order_review.html", {
        "order": order, "items": items, "errors": errors, "days_left": services.days_left(order),
        "events": order.events.filter(is_internal=False)[:10], "post": request.POST,
    })


@login_required
def edit_review(request, pk):
    review = get_object_or_404(Review.objects.with_relations(), pk=pk, user=request.user)
    if not review.can_edit:
        messages.info(request, "Đánh giá chỉ sửa được trong 7 ngày sau khi gửi.")
        return redirect("reviews:mine")
    error = None
    if request.method == "POST":
        try:
            rating = int(request.POST.get("rating", 0))
            if not 1 <= rating <= 5:
                raise ValidationError("Hãy chọn số sao.")
            remove = [int(x) for x in request.POST.getlist("remove_image") if x.isdigit()]
            new_images = request.FILES.getlist("images")
            if review.images.exclude(pk__in=remove).count() + len(new_images) > services.MAX_IMAGES:
                raise ValidationError(f"Tối đa {services.MAX_IMAGES} ảnh.")
            services.clean_images(new_images)
        except (ValueError, ValidationError) as e:
            error = e.messages[0] if isinstance(e, ValidationError) else "Hãy chọn số sao."
        else:
            services.update_review(review, rating, request.POST.get("content", "").strip()[:2000], new_images, remove)
            messages.success(request, "Đã cập nhật đánh giá.")
            return redirect("/tai-khoan/danh-gia/?tab=da")
    return render(request, "reviews/edit_review.html", {"review": review, "error": error})


def product_reviews(request, product_id):
    """Danh sách đánh giá trên trang sản phẩm: lọc và xem thêm bằng htmx."""
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    key = request.GET.get("loc", "")
    if key not in dict(services.FILTERS):
        raise Http404
    page = services.review_page(product, key, request.GET.get("trang", 1))
    template = "reviews/partials/review_items.html" if request.GET.get("them") else "reviews/partials/review_list.html"
    return render(request, template, {"product": product, "review_page": page, "review_filter": key,
                                      "review_summary": services.summary(product)})
