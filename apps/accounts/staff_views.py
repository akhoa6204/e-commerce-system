"""Khu quản trị khách hàng."""
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, F, Max, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.orders.models import Order
from apps.orders.staff_views import staff_required

from .models import User

SORTS = [("", "Mới đăng ký"), ("chi-tieu", "Chi tiêu nhiều nhất"), ("don", "Nhiều đơn nhất"), ("gan-day", "Mua gần đây")]
SORT_FIELDS = {"": "-date_joined", "chi-tieu": F("spent").desc(nulls_last=True), "don": "-n_orders", "gan-day": F("last_order").desc(nulls_last=True)}


def customer_queryset():
    paid = ~Q(orders__status=Order.Status.CANCELLED)
    return User.objects.filter(is_staff=False).annotate(
        n_orders=Count("orders", filter=paid, distinct=True), spent=Sum("orders__total", filter=paid & Q(orders__status=Order.Status.DELIVERED)),
        last_order=Max("orders__created_at"))


@staff_required
def customer_list(request):
    p = request.GET
    qs = customer_queryset()
    if p.get("q"):
        q = p["q"].strip()
        qs = qs.filter(Q(full_name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q.replace(" ", "")))
    if p.get("loc") == "nhan-email":
        qs = qs.filter(marketing_opt_in=True)
    elif p.get("loc") == "chua-mua":
        qs = qs.filter(n_orders=0)
    elif p.get("loc") == "da-mua":
        qs = qs.filter(n_orders__gt=0)
    elif p.get("loc") == "bi-khoa":
        qs = qs.filter(is_active=False)
    qs = qs.order_by(SORT_FIELDS.get(p.get("sap-xep", ""), "-date_joined"), "-id")
    base = User.objects.filter(is_staff=False)
    return render(request, "accounts/staff/customers.html", {
        "page": Paginator(qs, 20).get_page(p.get("page")), "params": p, "sorts": SORTS,
        "totals": {"all": base.count(), "opt_in": base.filter(marketing_opt_in=True).count(),
                   "buyers": base.filter(orders__isnull=False).distinct().count()},
    })


@staff_required
def customer_detail(request, pk):
    customer = get_object_or_404(customer_queryset(), pk=pk)
    orders = customer.orders.prefetch_related("items").order_by("-created_at")
    return render(request, "accounts/staff/customer_detail.html", {
        "customer": customer, "orders": orders[:20], "addresses": customer.addresses.all(),
        "reviews": customer.reviews.select_related("product").order_by("-created_at")[:10],
        "tradeins": customer.tradeins.order_by("-created_at")[:10] if hasattr(customer, "tradeins") else [],
        "avg_order": (customer.spent or 0) / customer.n_orders if customer.n_orders else 0,
    })


@staff_required
@require_POST
def customer_action(request, pk):
    customer = get_object_or_404(User, pk=pk, is_staff=False)
    action = request.POST.get("action")
    if action in ("lock", "unlock"):
        customer.is_active = action == "unlock"
        customer.save(update_fields=["is_active"])
        messages.success(request, f"Đã {'mở khoá' if customer.is_active else 'khoá'} tài khoản {customer.full_name}.")
    elif action == "pos":
        pos = request.session.setdefault("pos", {"cart": {}, "customer": None, "coupon": "", "held": []})
        pos["customer"] = {"id": customer.pk}
        request.session.modified = True
        return redirect("staff_orders:pos")
    return redirect("staff_accounts:customer", pk=pk)
