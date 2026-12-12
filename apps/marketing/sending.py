"""Hàng đợi gửi email: tạo danh sách người nhận, gửi dần theo lô, email tự động."""
import logging
import math
from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags

from apps.core.emails import absolute_url, send_email

from .blocks import personalize, render_campaign
from .models import Campaign, Recipient, Suppression
from .segments import campaign_users

logger = logging.getLogger(__name__)
MAX_PER_RUN = 300


def _text(html):
    return "\n".join(line.strip() for line in strip_tags(html).splitlines() if line.strip())


def build_message(campaign, recipient, test=False):
    html = render_campaign(campaign, recipient)
    subject = personalize(campaign.subject, recipient.name)
    if test:
        subject = f"[Thử] {subject}"
    unsub = absolute_url(reverse("marketing:unsubscribe", args=[recipient.token]))
    headers = {"List-Unsubscribe": f"<{unsub}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    msg = EmailMultiAlternatives(subject=subject, body=_text(html), from_email=settings.MARKETING_FROM_EMAIL,
                                 to=[recipient.email], headers=headers,
                                 reply_to=[settings.MARKETING_REPLY_TO] if settings.MARKETING_REPLY_TO else None)
    msg.attach_alternative(html, "text/html")
    return msg


def send_test(campaign, emails):
    """Gửi bản thử: không ghi nhận thống kê (người nhận tạm, không lưu)."""
    sent = 0
    for email in emails:
        r = Recipient(campaign=campaign, email=email, name="Minh Anh")
        try:
            build_message(campaign, r, test=True).send()
            sent += 1
        except Exception:  # noqa: BLE001
            logger.exception("Gửi thử thất bại tới %s", email)
    return sent


def queue_recipients(campaign):
    """Chụp danh sách người nhận tại thời điểm bắt đầu gửi."""
    rows = [Recipient(campaign=campaign, user=u, email=u.email.lower(), name=u.full_name) for u in campaign_users(campaign)]
    Recipient.objects.bulk_create(rows, ignore_conflicts=True)
    return len(rows)


def start(campaign):
    with transaction.atomic():
        campaign.status = Campaign.Status.SENDING
        campaign.started_at = campaign.started_at or timezone.now()
        campaign.save(update_fields=["status", "started_at", "updated_at"])
        queue_recipients(campaign)


def batch_size(campaign, total):
    """Chia đều số email trong spread_minutes (lệnh chạy mỗi phút)."""
    if not campaign.spread_minutes:
        return MAX_PER_RUN
    return max(1, min(MAX_PER_RUN, math.ceil(total / campaign.spread_minutes)))


def send_batch(campaign, limit=None):
    total = campaign.recipients.count()
    limit = limit or batch_size(campaign, total)
    blocked = set(Suppression.objects.values_list("email", flat=True))
    queue = list(campaign.recipients.filter(status=Recipient.Status.QUEUED).select_related("user")[:limit])
    sent = 0
    connection = get_connection()
    for r in queue:
        if r.email in blocked or (r.user and (not r.user.marketing_opt_in or not r.user.is_active)):
            r.status = Recipient.Status.SKIPPED
            r.save(update_fields=["status"])
            continue
        try:
            msg = build_message(campaign, r)
            msg.connection = connection
            msg.send()
            r.status, r.sent_at = Recipient.Status.SENT, timezone.now()
            sent += 1
        except Exception as exc:  # noqa: BLE001
            r.status, r.error = Recipient.Status.FAILED, str(exc)[:250]
        r.save(update_fields=["status", "sent_at", "error"])
    if not campaign.recipients.filter(status=Recipient.Status.QUEUED).exists():
        campaign.status, campaign.finished_at = Campaign.Status.SENT, timezone.now()
        campaign.save(update_fields=["status", "finished_at", "updated_at"])
    return sent


def run_campaigns(now=None):
    now = now or timezone.now()
    for c in Campaign.objects.filter(status=Campaign.Status.SCHEDULED, send_at__lte=now):
        start(c)
    total = 0
    for c in Campaign.objects.filter(status=Campaign.Status.SENDING):
        total += send_batch(c)
    return total


# ---- Email tự động (giao dịch, không cần đồng ý nhận tin khuyến mãi trừ nhắc giỏ hàng) ----

def review_invites(now=None):
    """Mời đánh giá 3 ngày sau khi giao hàng thành công."""
    from apps.orders.models import Order

    now = now or timezone.now()
    orders = Order.objects.filter(status=Order.Status.DELIVERED, review_invited_at__isnull=True,
                                  delivered_at__lte=now - timedelta(days=3), delivered_at__gte=now - timedelta(days=30)
                                  ).exclude(email="").prefetch_related("items")[:100]
    n = 0
    for o in orders:
        if o.has_review:
            Order.objects.filter(pk=o.pk).update(review_invited_at=now)
            continue
        if send_email(o.email, f"Bạn thấy đơn {o.code} thế nào?", "review_invite",
                      {"order": o, "review_url": absolute_url(o.get_absolute_url())}):
            n += 1
        Order.objects.filter(pk=o.pk).update(review_invited_at=now)
    return n


def cart_reminders(now=None):
    """Nhắc giỏ hàng bị bỏ quên sau 24 giờ (chỉ khách đồng ý nhận tin), mỗi giỏ một lần."""
    from apps.cart.models import Cart

    now = now or timezone.now()
    blocked = Suppression.objects.values("email")
    carts = (Cart.objects.filter(user__isnull=False, user__is_active=True, user__marketing_opt_in=True, reminded_at__isnull=True,
                                 updated_at__lte=now - timedelta(hours=24), updated_at__gte=now - timedelta(days=7),
                                 items__isnull=False).exclude(user__email__in=blocked).distinct()
             .select_related("user").prefetch_related("items__variant__option__product")[:100])
    n = 0
    for cart in carts:
        items = [i for i in cart.items.all() if i.available]
        if items and send_email(cart.user.email, "Giỏ hàng của bạn vẫn đang chờ", "cart_reminder",
                                {"user": cart.user, "items": items[:3], "more": max(0, len(items) - 3),
                                 "cart_url": absolute_url("/gio-hang/")}, from_email=settings.MARKETING_FROM_EMAIL):
            n += 1
        Cart.objects.filter(pk=cart.pk).update(reminded_at=now)  # không đổi updated_at
    return n
