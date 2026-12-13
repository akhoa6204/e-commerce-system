from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.views.generic import TemplateView

from apps.core.mixins import StaffRequiredMixin
from apps.orders.models import Order

from . import stats


class DashboardView(StaffRequiredMixin, TemplateView):
    template_name = "dashboard/index.html"

    def get_template_names(self):
        if self.request.headers.get("HX-Request"):
            return ["dashboard/partials/revenue.html"]
        return [self.template_name]

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        period = self.request.GET.get("ky", "14")
        if period not in dict(stats.PERIODS):
            period = "14"
        ctx.update(period=period, periods=stats.PERIODS, chart=stats.revenue_series(period))
        if not self.request.headers.get("HX-Request"):
            ctx.update(today=stats.today_stats(), todo=stats.todo_counts(), best=stats.best_sellers(),
                       latest=Order.objects.select_related("user")[:6], low_stock=stats.low_stock_qs()[:6])
        return ctx


@staff_member_required(login_url="accounts:login")
def staff_search(request):
    """Tìm nhanh từ thanh trên cùng: đơn hàng, sản phẩm, khách hàng, phiếu thu cũ, bài viết."""
    from django.db.models import Q
    from django.shortcuts import redirect

    from apps.accounts.models import User
    from apps.catalog.models import Product
    from apps.news.models import Post
    from apps.orders.models import Order
    from apps.tradein.models import TradeIn

    q = request.GET.get("q", "").strip()
    results = {}
    if q:
        exact = Order.objects.filter(code__iexact=q).first()
        if exact:
            return redirect("staff_orders:detail", code=exact.code)
        slip = TradeIn.objects.filter(code__iexact=q).first()
        if slip:
            return redirect("staff_tradein:slip", code=slip.code)
        digits = q.replace(" ", "")
        results = {
            "orders": Order.objects.filter(Q(code__icontains=q) | Q(phone__icontains=digits) | Q(full_name__icontains=q) | Q(email__icontains=q)).order_by("-created_at")[:8],
            "products": Product.objects.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(options__colors__sku__icontains=q)).select_related("category").distinct()[:8],
            "customers": User.objects.filter(is_staff=False).filter(Q(full_name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=digits))[:8],
            "tradeins": TradeIn.objects.filter(Q(code__icontains=q) | Q(phone__icontains=digits) | Q(full_name__icontains=q) | Q(model_name__icontains=q))[:5],
            "posts": Post.objects.filter(title__icontains=q)[:5],
        }
    return render(request, "dashboard/search.html", {"q": q, "results": results, "count": sum(len(v) for v in results.values())})


# ---- Cài đặt cửa hàng ----
SETTINGS_TABS = [
    ("thong-tin", "Thông tin cửa hàng", "store"),
    ("thanh-toan", "Thanh toán", "cash"),
    ("van-chuyen", "Vận chuyển", "truck"),
    ("nhan-vien", "Nhân viên", "users"),
    ("email", "Email gửi đi", "mail"),
]


@staff_member_required(login_url="accounts:login")
def store_settings(request):
    from django.conf import settings as conf
    from django.contrib import messages
    from django.contrib.auth import get_user_model
    from django.shortcuts import redirect

    from apps.core.models import store
    from apps.news.models import NewsSettings
    from apps.payments.sepay import bank_info

    from .settings_forms import InfoForm, PaymentForm, ShippingForm

    tab = request.GET.get("muc", "thong-tin")
    if tab not in dict((k, l) for k, l, _ in SETTINGS_TABS):
        tab = "thong-tin"
    obj, news = store(), NewsSettings.load()
    form_cls = {"thong-tin": InfoForm, "thanh-toan": PaymentForm, "van-chuyen": ShippingForm}.get(tab)
    can_edit = request.user.is_superuser
    form = None
    if form_cls:
        initial = {"news_in_menu": news.show_in_menu} if tab == "thong-tin" else None
        data = request.POST if request.method == "POST" and can_edit else None
        form = form_cls(data, instance=obj, initial=initial)
        if not can_edit:
            for f in form.fields.values():
                f.disabled = True
        if data is not None and form.is_valid():
            form.save()
            if tab == "thong-tin":
                news.show_in_menu = form.cleaned_data["news_in_menu"]
                news.save(update_fields=["show_in_menu"])
            messages.success(request, "Đã lưu cài đặt.")
            return redirect(f"{request.path}?muc={tab}")
    ctx = {"tab": tab, "tabs": SETTINGS_TABS, "form": form, "obj": obj, "can_edit": can_edit,
           "tab_label": dict((k, l) for k, l, _ in SETTINGS_TABS)[tab]}
    if tab == "thanh-toan":
        ctx["bank"] = bank_info()
    if tab == "nhan-vien":
        ctx["staff"] = get_user_model().objects.filter(is_staff=True, is_active=True).order_by("-is_superuser", "full_name")
    if tab == "email":
        smtp = conf.EMAIL_BACKEND.endswith("smtp.EmailBackend")
        ctx["mail"] = {"smtp": smtp, "host": getattr(conf, "EMAIL_HOST", "") if smtp else "",
                       "from": conf.DEFAULT_FROM_EMAIL, "marketing": getattr(conf, "MARKETING_FROM_EMAIL", conf.DEFAULT_FROM_EMAIL)}
    return render(request, "dashboard/settings.html", ctx)
