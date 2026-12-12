"""Khu quản trị đánh giá: trả lời, ẩn/hiện."""
from datetime import timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.catalog.models import Category
from apps.orders.staff_views import staff_required

from .models import Review


@staff_required
def review_list(request):
    p = request.GET
    base = Review.objects.select_related("user", "product__category", "variant__option", "order_item__order").prefetch_related("images")
    if p.get("q"):
        q = p["q"].strip()
        base = base.filter(Q(product__name__icontains=q) | Q(user__full_name__icontains=q) | Q(order_item__order__code__icontains=q) | Q(content__icontains=q))
    if p.get("sao", "").isdigit():
        base = base.filter(rating=int(p["sao"]))
    if p.get("anh") == "co":
        base = base.filter(images__isnull=False).distinct()
    elif p.get("anh") == "khong":
        base = base.filter(images__isnull=True)
    if p.get("danh-muc"):
        base = base.filter(product__category__slug=p["danh-muc"])
    groups = {"chua": Q(is_visible=True, reply=""), "da": Q(is_visible=True) & ~Q(reply=""), "an": Q(is_visible=False)}
    tab = p.get("tl", "chua") if p.get("tl", "chua") in groups or p.get("tl") == "tat-ca" else "chua"
    tabs = [(k, label, base.filter(groups[k]).count()) for k, label in [("chua", "Chưa trả lời"), ("da", "Đã trả lời"), ("an", "Đã ẩn")]]
    tabs.append(("tat-ca", "Tất cả", base.count()))
    qs = base if tab == "tat-ca" else base.filter(groups[tab])
    qs = qs.order_by("rating", "-created_at") if tab == "chua" else qs.order_by("-created_at")
    month = Review.objects.filter(created_at__gte=timezone.now() - timedelta(days=30), is_visible=True).aggregate(avg=Avg("rating"), n=Count("id"))
    return render(request, "reviews/staff/list.html", {
        "page": Paginator(qs, 15).get_page(p.get("page")), "tabs": tabs, "tab": tab, "params": p, "month": month,
        "categories": Category.objects.order_by("order"),
    })


@staff_required
@require_POST
def review_action(request, pk):
    review = get_object_or_404(Review, pk=pk)
    action = request.POST.get("action")
    if action == "reply":
        text = request.POST.get("reply", "").strip()[:2000]
        review.reply = text
        review.replied_by, review.replied_at = (request.user, timezone.now()) if text else (None, None)
        review.save(update_fields=["reply", "replied_by", "replied_at", "updated_at"])
        messages.success(request, "Đã gửi trả lời, khách thấy ngay dưới đánh giá." if text else "Đã xoá câu trả lời.")
    elif action in ("hide", "show"):
        review.is_visible = action == "show"
        review.save(update_fields=["is_visible", "updated_at"])
        review.product.refresh_rating()
        messages.success(request, "Đã ẩn đánh giá khỏi cửa hàng." if action == "hide" else "Đã hiện lại đánh giá.")
    return redirect(request.POST.get("next") or "staff_reviews:list")
