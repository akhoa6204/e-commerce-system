"""Quản trị email: danh sách chiến dịch, soạn 4 bước, trình dựng kéo thả, gửi thử, theo dõi kết quả."""
import json
from datetime import timedelta

from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from apps.catalog.models import Brand, Category, Product
from apps.core.forms import StyledModelForm
from apps.orders.models import Order
from apps.orders.staff_views import staff_required
from apps.promotions.models import Promotion

from . import blocks as B
from . import sending
from .models import Campaign, Recipient, Segment, Suppression
from .segments import base_users, campaign_users, exclusion_counts, segment_users

SPREAD_CHOICES = [(0, "Gửi hết ngay"), (15, "15 phút"), (30, "30 phút"), (60, "1 giờ"), (120, "2 giờ")]
ATTRIBUTION_DAYS = 3


# ---------- Số liệu ----------

def _rate(part, total):
    return part * 100 / total if total else None


def campaign_stats(c):
    agg = c.recipients.aggregate(
        total=Count("id"), sent=Count("id", filter=Q(status=Recipient.Status.SENT)),
        queued=Count("id", filter=Q(status=Recipient.Status.QUEUED)), failed=Count("id", filter=Q(status=Recipient.Status.FAILED)),
        skipped=Count("id", filter=Q(status=Recipient.Status.SKIPPED)),
        opened=Count("id", filter=Q(opened_at__isnull=False)), clicked=Count("id", filter=Q(clicked_at__isnull=False)),
        unsub=Count("id", filter=Q(unsubscribed_at__isnull=False)))
    agg["open_rate"] = _rate(agg["opened"], agg["sent"])
    agg["click_rate"] = _rate(agg["clicked"], agg["sent"])
    agg["unsub_rate"] = _rate(agg["unsub"], agg["sent"])
    done = agg["total"] - agg["queued"]
    agg["progress"] = int(done * 100 / agg["total"]) if agg["total"] else 0
    agg["revenue"], agg["orders"] = campaign_revenue([c])
    return agg


def campaign_revenue(campaigns):
    """Đơn (không huỷ) khách đặt trong 3 ngày sau khi bấm link email."""
    total, ids = 0, set()
    clicks = Recipient.objects.filter(campaign__in=campaigns, clicked_at__isnull=False, user__isnull=False).values_list("user_id", "clicked_at")
    for user_id, at in clicks:
        for pk, amount in Order.objects.filter(user_id=user_id, created_at__gte=at, created_at__lte=at + timedelta(days=ATTRIBUTION_DAYS)
                                               ).exclude(status=Order.Status.CANCELLED).values_list("pk", "total"):
            if pk not in ids:
                ids.add(pk)
                total += amount
    return total, len(ids)


def automatic_emails():
    now = timezone.now()
    since = now - timedelta(days=30)
    User = get_user_model()
    from apps.cart.models import Cart

    orders = Order.objects.filter(created_at__gte=since)
    return [
        ("Xác nhận đơn hàng", "Khi khách đặt hàng xong", True, orders.exclude(email="").count(), "order"),
        ("Chào mừng, xác nhận email", "Khi tạo tài khoản", True, User.objects.filter(date_joined__gte=since, is_staff=False).count(), "welcome"),
        ("Quên mật khẩu (mã OTP)", "Khi khách yêu cầu", True, None, "reset"),
        ("Đã nhận thanh toán", "Khi SePay báo nhận đủ tiền chuyển khoản", True,
         orders.filter(payment_status=Order.PaymentStatus.PAID, payment_method=Order.Payment.BANK).count(), "paid"),
        ("Đơn đã huỷ", "Khi đơn bị huỷ, kèm lý do", True, Order.objects.filter(cancelled_at__gte=since).count(), "cancelled"),
        ("Mời đánh giá", "3 ngày sau khi giao thành công", False, Order.objects.filter(review_invited_at__gte=since).count(), "review"),
        ("Nhắc giỏ hàng", "Giỏ còn hàng sau 24 giờ chưa đặt · chỉ khách nhận tin", False,
         Cart.objects.filter(reminded_at__gte=since).count(), "cart"),
    ]


@staff_required
def campaign_list(request):
    subscribers = base_users().filter(is_staff=False)
    recent = list(Campaign.objects.filter(status=Campaign.Status.SENT).order_by("-finished_at")[:5])
    rates = [s["open_rate"] for s in map(campaign_stats, recent) if s["open_rate"] is not None]
    all_sent = Recipient.objects.filter(status=Recipient.Status.SENT)
    sent_count = all_sent.count()
    revenue, _ = campaign_revenue(Campaign.objects.exclude(status=Campaign.Status.DRAFT))
    campaigns = list(Campaign.objects.prefetch_related("segments").annotate(n=Count("recipients")))
    for c in campaigns:
        c.stats = campaign_stats(c) if c.n else None
        c.audience = ", ".join(s.name for s in c.segments.all()) or "Chưa chọn"
        c.audience_count = c.n or (campaign_users(c).count() if c.is_editable else 0)
    return render(request, "marketing/staff/list.html", {
        "campaigns": campaigns,
        "subscribers": subscribers.count(),
        "new_subscribers": subscribers.filter(date_joined__gte=timezone.now() - timedelta(days=30)).count(),
        "open_rate": sum(rates) / len(rates) if rates else None, "revenue": revenue,
        "unsub_rate": _rate(Recipient.objects.filter(unsubscribed_at__isnull=False).count(), sent_count),
        "automatic": automatic_emails(),
        "sender": _sender_info(),
    })


def _sender_info():
    from django.conf import settings

    backend = settings.EMAIL_BACKEND.rsplit(".", 1)[-1]
    return [
        ("Địa chỉ gửi đơn hàng", settings.DEFAULT_FROM_EMAIL),
        ("Địa chỉ gửi khuyến mãi", settings.MARKETING_FROM_EMAIL),
        ("Dịch vụ gửi", getattr(settings, "EMAIL_HOST", "") or ("In ra console (chưa cấu hình SMTP)" if backend == "EmailBackend" else backend)),
        ("Giới hạn", f"{sending.MAX_PER_RUN} email/phút"),
    ]


# ---------- Soạn chiến dịch ----------

class CampaignForm(StyledModelForm):
    class Meta:
        model = Campaign
        fields = ["name", "subject", "preheader", "promotion", "spread_minutes"]
        widgets = {"spread_minutes": forms.Select(choices=SPREAD_CHOICES)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["promotion"].queryset = Promotion.objects.exclude(kind=Promotion.Kind.INFO).order_by("-created_at")
        self.fields["subject"].required = True
        self.fields["name"].required = False


def _segment_rows(selected):
    rows = []
    for s in Segment.objects.select_related("brand", "category"):
        rows.append({"seg": s, "count": segment_users(s).count(), "checked": s.pk in selected})
    return rows


def _edit_context(c, form, selected=None):
    selected = set(selected if selected is not None else c.segments.values_list("pk", flat=True)) if c.pk else set(selected or [])
    recipients = campaign_users(c).count() if c.pk else 0
    return {
        "c": c, "form": form, "segments": _segment_rows(selected), "exclusions": exclusion_counts(),
        "recipients": recipients, "spread_choices": SPREAD_CHOICES,
        "layout_json": json.dumps([{"block": b, "label": dict(B.BLOCK_TYPES).get(b.get("type"), b.get("type")), "summary": B.summary(b)}
                                   for b in c.blocks], ensure_ascii=False),
        "blocks_json": json.dumps(c.blocks, ensure_ascii=False), "block_types": B.BLOCK_TYPES,
        "defaults_json": json.dumps({k: B.default_block(k) for k, _ in B.BLOCK_TYPES}, ensure_ascii=False),
        "segment_form": SegmentForm(),
        "end_at": (c.send_at + timedelta(minutes=c.spread_minutes)) if c.send_at else None,
    }


def _parse_blocks(raw):
    if raw is None:
        return None
    try:
        data = json.loads(raw or "[]")
    except ValueError:
        return None
    types = dict(B.BLOCK_TYPES)
    return [b for b in data if isinstance(b, dict) and b.get("type") in types] if isinstance(data, list) else None


def _test_emails(raw):
    emails = [e.strip() for e in (raw or "").replace(";", ",").split(",") if e.strip()]
    for e in emails:
        validate_email(e)
    if not emails or len(emails) > 5:
        raise ValidationError("Nhập 1 đến 5 email, cách nhau bằng dấu phẩy.")
    return emails


@staff_required
def campaign_edit(request, pk=None):
    c = get_object_or_404(Campaign, pk=pk) if pk else Campaign(accent="#B42318")
    if c.pk and not c.is_editable:
        return campaign_report(request, c)
    if request.method == "POST":
        form = CampaignForm(request.POST, instance=c)
        action = request.POST.get("action", "save")
        selected = [int(i) for i in request.POST.getlist("segments") if i.isdigit()]
        blocks = _parse_blocks(request.POST.get("blocks"))
        if form.is_valid():
            c = form.save(commit=False)
            c.name = c.name or c.subject[:160]
            if blocks is not None:
                c.blocks = blocks
            if action == "from_promo" and c.promotion:
                c.blocks = B.from_promotion(c.promotion)
            c.created_by = c.created_by or request.user
            if action in ("send", "schedule"):
                when = timezone.now() if action == "send" else _parse_when(request.POST.get("send_at"))
                problem = _send_problem(c, selected, when)
                if problem:
                    messages.error(request, problem)
                    c.save()
                    c.segments.set(selected)
                    return render(request, "marketing/staff/edit.html", _edit_context(c, form, selected))
                c.status, c.send_at = Campaign.Status.SCHEDULED, when
            c.save()
            c.segments.set(selected)
            if action == "test":
                try:
                    emails = _test_emails(request.POST.get("test_emails"))
                except ValidationError as e:
                    messages.error(request, e.messages[0])
                else:
                    n = sending.send_test(c, emails)
                    messages.success(request, f"Đã gửi bản thử đến {', '.join(emails)}." if n else "Không gửi được bản thử, kiểm tra cấu hình SMTP.")
            elif action == "builder":
                return redirect("staff_marketing:builder", c.pk)
            elif action == "send":
                sending.start(c)
                messages.success(request, "Đã bắt đầu gửi. Email được gửi dần theo lô mỗi phút.")
                return redirect("staff_marketing:edit", c.pk)
            elif action == "schedule":
                messages.success(request, f"Đã hẹn gửi lúc {timezone.localtime(c.send_at):%H:%M %d/%m/%Y}.")
                return redirect("staff_marketing:list")
            elif action == "from_promo":
                messages.success(request, "Đã dựng lại bố cục từ chương trình khuyến mãi.")
            else:
                messages.success(request, "Đã lưu bản nháp.")
            return redirect("staff_marketing:edit", c.pk)
        return render(request, "marketing/staff/edit.html", _edit_context(c, form, selected))
    if c.pk and c.status == Campaign.Status.SCHEDULED:
        messages.info(request, "Chiến dịch đang hẹn giờ. Lưu thay đổi sẽ giữ lịch, bấm Chuyển về nháp để huỷ hẹn.")
    initial = {}
    promo = Promotion.objects.filter(pk=request.GET.get("km") or 0).first()
    if promo and not c.pk:
        c.promotion, c.subject, c.name, c.blocks = promo, promo.title[:150], promo.name, B.from_promotion(promo)
    return render(request, "marketing/staff/edit.html", _edit_context(c, CampaignForm(instance=c, initial=initial)))


def _parse_when(raw):
    dt = parse_datetime(raw or "")
    if dt and timezone.is_naive(dt):
        dt = timezone.make_aware(dt)
    return dt


def _send_problem(c, selected, when):
    if not c.subject:
        return "Nhập tiêu đề email."
    if not c.blocks:
        return "Email chưa có nội dung."
    if not selected:
        return "Chọn ít nhất một nhóm người nhận."
    if when is None:
        return "Chọn thời điểm gửi."
    if when < timezone.now() - timedelta(minutes=1):
        return "Thời điểm hẹn gửi đã qua."
    c.save()
    c.segments.set(selected)
    if not campaign_users(c).exists():
        return "Các nhóm đã chọn chưa có ai nhận tin."
    return ""


def campaign_report(request, c):
    stats = campaign_stats(c)
    top = (c.recipients.filter(clicked_at__isnull=False).order_by("-clicked_at")[:8])
    return render(request, "marketing/staff/report.html", {"c": c, "s": stats, "clicked": top,
                                                           "failed": c.recipients.filter(status=Recipient.Status.FAILED)[:10]})


@staff_required
@require_POST
def campaign_action(request, pk):
    c = get_object_or_404(Campaign, pk=pk)
    action = request.POST.get("action")
    S = Campaign.Status
    if action == "pause" and c.status == S.SENDING:
        c.status = S.PAUSED
        messages.success(request, "Đã tạm dừng. Phần chưa gửi được giữ lại.")
    elif action == "resume" and c.status == S.PAUSED:
        c.status = S.SENDING
        messages.success(request, "Đã tiếp tục gửi.")
    elif action == "cancel" and c.status in (S.SCHEDULED, S.SENDING, S.PAUSED):
        if c.status == S.SCHEDULED:
            c.status = S.DRAFT
            messages.success(request, "Đã huỷ hẹn giờ, chiến dịch về bản nháp.")
        else:
            c.recipients.filter(status=Recipient.Status.QUEUED).update(status=Recipient.Status.SKIPPED)
            c.status, c.finished_at = S.CANCELLED, timezone.now()
            messages.success(request, "Đã dừng hẳn chiến dịch. Phần chưa gửi bị huỷ.")
    elif action == "duplicate":
        copy = Campaign.objects.create(name=f"{c.name} (bản sao)", subject=c.subject, preheader=c.preheader, promotion=c.promotion,
                                       blocks=c.blocks, accent=c.accent, spread_minutes=c.spread_minutes, created_by=request.user)
        copy.segments.set(c.segments.all())
        messages.success(request, "Đã tạo bản sao.")
        return redirect("staff_marketing:edit", copy.pk)
    elif action == "delete" and c.status in (S.DRAFT, S.CANCELLED):
        c.delete()
        messages.success(request, "Đã xoá chiến dịch.")
        return redirect("staff_marketing:list")
    else:
        messages.error(request, "Không thực hiện được thao tác này.")
        return redirect(c.get_absolute_url())
    c.save()
    return redirect(c.get_absolute_url())


# ---------- Trình dựng kéo thả ----------

def _product_options():
    rows = []
    for p in Product.objects.visible().for_cards().order_by("name")[:400]:
        v = p.card_variant
        if v:
            rows.append({"id": p.pk, "name": p.name, "price": int(v.price), "compare": int(v.compare_price or 0), "stock": v.stock})
    return rows


@staff_required
def builder(request, pk):
    c = get_object_or_404(Campaign, pk=pk)
    if not c.is_editable:
        messages.error(request, "Chiến dịch đã gửi, không sửa được nội dung.")
        return redirect(c.get_absolute_url())
    if request.method == "POST":
        blocks = _parse_blocks(request.POST.get("blocks"))
        if blocks is not None:
            c.blocks = blocks
        accent = request.POST.get("accent", "")
        if len(accent) == 7 and accent.startswith("#"):
            c.accent = accent
        c.save(update_fields=["blocks", "accent", "updated_at"])
        if request.POST.get("action") == "test":
            try:
                emails = _test_emails(request.POST.get("test_emails"))
                n = sending.send_test(c, emails)
                messages.success(request, f"Đã gửi bản thử đến {', '.join(emails)}." if n else "Không gửi được bản thử.")
            except ValidationError as e:
                messages.error(request, e.messages[0])
            return redirect("staff_marketing:builder", c.pk)
        if request.POST.get("action") == "done":
            messages.success(request, "Đã lưu nội dung email.")
            return redirect(c.get_absolute_url())
        messages.success(request, "Đã lưu.")
        return redirect("staff_marketing:builder", c.pk)
    coupons = Promotion.objects.filter(kind=Promotion.Kind.COUPON).exclude(code="").order_by("-created_at")
    return render(request, "marketing/staff/builder.html", {
        "c": c, "block_types": B.BLOCK_TYPES, "product_rules": B.PRODUCT_RULES,
        "blocks_json": json.dumps(c.blocks, ensure_ascii=False),
        "defaults_json": json.dumps({k: B.default_block(k) for k, _ in B.BLOCK_TYPES}, ensure_ascii=False),
        "products_json": json.dumps(_product_options(), ensure_ascii=False),
        "coupons_json": json.dumps([{"id": p.pk, "label": f"{p.code} · {p.discount_text}"} for p in coupons], ensure_ascii=False),
        "test_email": request.user.email,
        "initial_sel": request.GET.get("sel", ""),
    })


@staff_required
@require_POST
def builder_render(request, pk):
    c = get_object_or_404(Campaign, pk=pk)
    blocks = _parse_blocks(request.POST.get("blocks")) or []
    return HttpResponse(B.render_canvas(blocks, request.POST.get("accent") or c.accent))


@xframe_options_sameorigin
@staff_required
def preview(request, pk):
    c = get_object_or_404(Campaign, pk=pk)
    return HttpResponse(B.render_campaign(c, preview=True))


# ---------- Nhóm người nhận ----------

class SegmentForm(StyledModelForm):
    class Meta:
        model = Segment
        fields = ["name", "description", "rule", "days", "brand", "category"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["brand"].queryset = Brand.objects.order_by("name")
        self.fields["category"].queryset = Category.objects.order_by("order", "name")

    def clean(self):
        data = super().clean()
        if data.get("rule") == Segment.Rule.BRAND_FANS and not data.get("brand"):
            self.add_error("brand", "Chọn hãng.")
        if data.get("rule") == Segment.Rule.CATEGORY_BUYERS and not data.get("category"):
            self.add_error("category", "Chọn danh mục.")
        return data


@staff_required
@require_POST
def segment_save(request):
    form = SegmentForm(request.POST)
    back = request.POST.get("next") or reverse("staff_marketing:list")
    if form.is_valid():
        seg = form.save()
        messages.success(request, f"Đã tạo nhóm “{seg.name}” · {segment_users(seg).count()} người.")
    else:
        messages.error(request, "Không tạo được nhóm: " + "; ".join(e for errs in form.errors.values() for e in errs))
    return redirect(back if back.startswith("/") else reverse("staff_marketing:list"))


# ---------- Xem mẫu email tự động ----------

@staff_required
def automatic_preview(request, key):
    from apps.core.emails import render_email

    order = Order.objects.prefetch_related("items", "adjustments").order_by("-created_at").first()
    user = request.user
    ctx = {"order": order, "items": order.items.all() if order else [], "adjustments": order.adjustments.all() if order else [],
           "first_name": user.get_short_name(), "masked_phone": "0903 ••• 218", "bank": {}, "user": user,
           "masked_email": "a••••@example.com", "verify_url": "#", "perks": [("Theo dõi đơn hàng", "Xem trạng thái giao hàng mọi lúc")],
           "code": "482913", "review_url": "#", "cart_url": "#", "items_cart": []}
    template = {"order": "order_confirmation", "paid": "order_confirmation", "cancelled": "order_confirmation", "welcome": "welcome",
                "reset": "password_reset_code", "review": "review_invite", "cart": "cart_reminder"}.get(key)
    if not template or (template in ("order_confirmation", "review_invite") and not order):
        return HttpResponse("Chưa có dữ liệu mẫu cho email này.", content_type="text/plain; charset=utf-8")
    ctx["paid"] = key == "paid"
    ctx["cancelled"] = key == "cancelled"
    if key == "cart":
        from apps.cart.models import CartItem

        ctx["items"] = list(CartItem.objects.select_related("variant__option__product")[:3])
    html, _ = render_email(template, ctx)
    return HttpResponse(html)
