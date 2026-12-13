from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, FormView, UpdateView

from .forms import (AddressForm, ChangePasswordForm, ForgotEmailForm, InvoiceProfileForm, LoginForm, ProfileForm,
                    RegisterForm, ResetCodeForm, SetPasswordForm)
from .models import Address, InvoiceProfile, User
from . import services


def _safe_next(request, default="core:home"):
    nxt = request.POST.get("next") or request.GET.get("next")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return reverse(default)


class LoginView(FormView):
    template_name = "accounts/login.html"
    form_class = LoginForm

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(_safe_next(request))
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "request": self.request}

    def form_valid(self, form):
        login(self.request, form.user)
        if not form.cleaned_data.get("remember"):
            self.request.session.set_expiry(0)
        if form.user.is_staff and not (self.request.POST.get("next") or self.request.GET.get("next")):
            return redirect("dashboard:index")
        return redirect(_safe_next(self.request))


class RegisterView(CreateView):
    template_name = "accounts/register.html"
    form_class = RegisterForm

    def form_valid(self, form):
        user = form.save()
        login(self.request, user, backend="apps.accounts.backends.EmailOrPhoneBackend")
        services.send_welcome_email(user)
        messages.success(self.request, "Tạo tài khoản thành công. Kiểm tra email để xác nhận tài khoản.")
        return redirect(_safe_next(self.request))


@require_POST
def logout_view(request):
    logout(request)
    return redirect("core:home")


def verify_email(request, token):
    user = services.read_verify_token(token)
    if not user:
        messages.error(request, "Liên kết xác nhận không hợp lệ hoặc đã hết hạn.")
    else:
        user.email_verified = True
        user.save(update_fields=["email_verified"])
        messages.success(request, "Đã xác nhận email. Cảm ơn bạn!")
    return redirect("accounts:profile" if request.user.is_authenticated else "accounts:login")


@login_required
@require_POST
def resend_verification(request):
    if not request.user.email_verified:
        services.send_welcome_email(request.user)
        messages.success(request, "Đã gửi lại email xác nhận.")
    return redirect("accounts:profile")


class ForgotPasswordView(View):
    """Quên mật khẩu 3 bước: nhập email -> nhập mã OTP -> đặt mật khẩu mới. Trạng thái lưu trong session."""

    template_name = "accounts/forgot_password.html"
    SESSION_KEY = "pwreset"

    def _state(self):
        return self.request.session.get(self.SESSION_KEY, {})

    def _save(self, **kw):
        self.request.session[self.SESSION_KEY] = {**self._state(), **kw}

    def _render(self, step, form, **ctx):
        return render(self.request, self.template_name, {"step": step, "form": form, **ctx})

    def get(self, request):
        state = self._state()
        if request.GET.get("lai"):
            request.session.pop(self.SESSION_KEY, None)
            state = {}
        step = state.get("step", 1)
        form = {1: ForgotEmailForm, 2: ResetCodeForm, 3: SetPasswordForm}[step]()
        return self._render(step, form, masked=state.get("masked"))

    def post(self, request):
        state = self._state()
        step = int(request.POST.get("step", state.get("step", 1)))
        if request.POST.get("resend") and state.get("uid"):
            user = User.objects.filter(pk=state["uid"]).first()
            if user:
                services.issue_reset_code(user)
                messages.info(request, "Đã gửi lại mã xác thực.")
            return redirect("accounts:forgot_password")

        if step == 1:
            form = ForgotEmailForm(request.POST)
            if not form.is_valid():
                return self._render(1, form)
            user = User.objects.filter(email__iexact=form.cleaned_data["email"], is_active=True).first()
            # Không tiết lộ email có tồn tại hay không: luôn chuyển sang bước 2.
            if user:
                services.issue_reset_code(user)
            self._save(step=2, uid=user.pk if user else None, masked=services.mask_email(form.cleaned_data["email"]))
            return redirect("accounts:forgot_password")

        if step == 2:
            form = ResetCodeForm(request.POST)
            user = User.objects.filter(pk=state.get("uid")).first()
            if form.is_valid():
                if user and services.check_reset_code(user, form.cleaned_data["code"]):
                    self._save(step=3, verified=True)
                    return redirect("accounts:forgot_password")
                form.add_error("code", "Mã không đúng hoặc đã hết hạn.")
            return self._render(2, form, masked=state.get("masked"))

        if step == 3 and state.get("verified"):
            form = SetPasswordForm(request.POST)
            user = User.objects.filter(pk=state.get("uid")).first()
            if form.is_valid() and user:
                user.set_password(form.cleaned_data["password1"])
                user.save(update_fields=["password"])
                services.consume_reset_codes(user)
                request.session.pop(self.SESSION_KEY, None)
                messages.success(request, "Đã đặt lại mật khẩu. Mời bạn đăng nhập.")
                return redirect("accounts:login")
            return self._render(3, form)
        request.session.pop(self.SESSION_KEY, None)
        return redirect("accounts:forgot_password")


# ---- Khu tài khoản ----

@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        email_changed = "email" in form.changed_data
        user = form.save(commit=False)
        if email_changed:
            user.email_verified = False
        user.save()
        if email_changed:
            services.send_welcome_email(user)
        messages.success(request, "Đã lưu thông tin tài khoản.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form})


@login_required
def account_home(request):
    """Trang Tài khoản: trên điện thoại là menu chính; máy tính có thêm menu trái."""
    from django.db.models import Count

    from apps.orders.models import Order

    orders = request.user.orders.all()
    counts = dict(orders.order_by().values_list("status").annotate(n=Count("id")))
    try:
        from apps.reviews.services import pending_orders

        to_review = sum(len(p["items"]) for p in pending_orders(request.user))
    except ImportError:
        to_review = 0
    shortcuts = [
        ("pending", "Chờ xác nhận", "clock", counts.get(Order.Status.PENDING, 0), "/tai-khoan/don-hang/?status=pending"),
        ("processing", "Đang chuẩn bị", "package", counts.get(Order.Status.PROCESSING, 0), "/tai-khoan/don-hang/?status=processing"),
        ("shipping", "Đang giao", "truck", counts.get(Order.Status.SHIPPING, 0), "/tai-khoan/don-hang/?status=shipping"),
        ("review", "Chờ đánh giá", "star", to_review, "/tai-khoan/danh-gia/"),
    ]
    active = orders.filter(status__in=[Order.Status.PENDING, Order.Status.PROCESSING, Order.Status.SHIPPING]).order_by("-created_at").first()
    return render(request, "accounts/home.html", {"shortcuts": shortcuts, "active_order": active})


@login_required
def addresses(request):
    return render(request, "accounts/addresses.html", {"addresses": request.user.addresses.all()})


@login_required
def invoices(request):
    return render(request, "accounts/invoices.html", {"invoices": request.user.invoice_profiles.all()})


@login_required
def saved_coupons(request):
    """Mã đã lưu, chia 3 nhóm: còn hạn, đã dùng (khách đã dùng ít nhất một lần), hết hạn."""
    from apps.promotions.models import PromotionUsage, SavedCoupon

    used_ids = set(PromotionUsage.objects.filter(user=request.user).values_list("promotion_id", flat=True))
    groups = {"con-han": [], "da-dung": [], "het-han": []}
    for sc in SavedCoupon.objects.filter(user=request.user).select_related("promotion").order_by("-id"):
        promo = sc.promotion
        if promo.pk in used_ids and (promo.per_user_limit or promo.is_welcome or not promo.is_running):
            promo.used_at = PromotionUsage.objects.filter(user=request.user, promotion=promo).order_by("-created_at").values_list("created_at", flat=True).first()
            groups["da-dung"].append(promo)
        elif promo.is_running:
            groups["con-han"].append(promo)
        else:
            groups["het-han"].append(promo)
    tab = request.GET.get("tab", "con-han")
    if tab not in groups:
        tab = "con-han"
    tabs = [("con-han", "Còn hạn"), ("da-dung", "Đã dùng"), ("het-han", "Hết hạn")]
    return render(request, "accounts/coupons.html", {
        "tab": tab, "tabs": [(k, label, len(groups[k])) for k, label in tabs], "coupons": groups[tab]})


@login_required
def change_password(request):
    form = ChangePasswordForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        request.user.set_password(form.cleaned_data["password1"])
        request.user.save(update_fields=["password"])
        update_session_auth_hash(request, request.user)
        messages.success(request, "Đã đổi mật khẩu.")
        return redirect("accounts:change_password")
    return render(request, "accounts/change_password.html", {"form": form})


class OwnedMixin(LoginRequiredMixin):
    """Chỉ thao tác trên bản ghi của chính người dùng."""

    list_url = "accounts:profile"

    def get_queryset(self):
        return self.model.objects.filter(user=self.request.user)

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, self.success_message)
        return super().form_valid(form)

    def get_success_url(self):
        return _safe_next(self.request, self.list_url)


class AddressCreateView(OwnedMixin, CreateView):
    list_url = "accounts:addresses"
    model = Address
    form_class = AddressForm
    template_name = "accounts/address_form.html"
    success_message = "Đã thêm địa chỉ."

    def get_initial(self):
        return {"full_name": self.request.user.full_name, "phone": self.request.user.phone}


class AddressUpdateView(OwnedMixin, UpdateView):
    list_url = "accounts:addresses"
    model = Address
    form_class = AddressForm
    template_name = "accounts/address_form.html"
    success_message = "Đã cập nhật địa chỉ."


class AddressDeleteView(OwnedMixin, DeleteView):
    list_url = "accounts:addresses"
    model = Address
    http_method_names = ["post"]

    def form_valid(self, form):
        was_default = self.object.is_default
        self.object.delete()
        if was_default and (first := self.request.user.addresses.first()):
            first.is_default = True
            first.save()
        messages.success(self.request, "Đã xoá địa chỉ.")
        return redirect(self.get_success_url())


@login_required
@require_POST
def address_make_default(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.is_default = True
    address.save()
    messages.success(request, "Đã đặt làm địa chỉ mặc định.")
    return redirect("accounts:addresses")


class InvoiceCreateView(OwnedMixin, CreateView):
    list_url = "accounts:invoices"
    model = InvoiceProfile
    form_class = InvoiceProfileForm
    template_name = "accounts/invoice_form.html"
    success_message = "Đã thêm thông tin xuất hóa đơn."


class InvoiceUpdateView(OwnedMixin, UpdateView):
    list_url = "accounts:invoices"
    model = InvoiceProfile
    form_class = InvoiceProfileForm
    template_name = "accounts/invoice_form.html"
    success_message = "Đã cập nhật thông tin xuất hóa đơn."


class InvoiceDeleteView(OwnedMixin, DeleteView):
    list_url = "accounts:invoices"
    model = InvoiceProfile
    http_method_names = ["post"]

    def form_valid(self, form):
        self.object.delete()
        messages.success(self.request, "Đã xoá thông tin xuất hóa đơn.")
        return redirect(self.get_success_url())
