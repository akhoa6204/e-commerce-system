"""Theo dõi mở/bấm và trang huỷ nhận tin (công khai, xác định người nhận bằng token)."""
import base64
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from django.conf import settings
from django.core import signing
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import Recipient, Suppression

PIXEL = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")


def open_pixel(request, token):
    Recipient.objects.filter(token=token, opened_at__isnull=True).update(opened_at=timezone.now())
    resp = HttpResponse(PIXEL, content_type="image/gif")
    resp["Cache-Control"] = "no-store"
    return resp


def _safe_target(url, campaign_id):
    site = urlsplit(settings.SITE_URL)
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https", "") or (parts.netloc and parts.netloc != site.netloc):
        return url if parts.scheme in ("http", "https") else "/"
    if parts.netloc == site.netloc or not parts.netloc:  # link nội bộ: gắn UTM để đo doanh thu
        q = dict(parse_qsl(parts.query))
        q.setdefault("utm_source", "email")
        q.setdefault("utm_campaign", str(campaign_id))
        return urlunsplit(("", "", parts.path or "/", urlencode(q), parts.fragment))
    return url


def click(request, token):
    r = get_object_or_404(Recipient, token=token)
    try:
        url = signing.loads(request.GET.get("u", ""), salt="email-click")
    except signing.BadSignature:
        url = "/"
    now = timezone.now()
    Recipient.objects.filter(pk=r.pk, clicked_at__isnull=True).update(clicked_at=now)
    Recipient.objects.filter(pk=r.pk, opened_at__isnull=True).update(opened_at=now)
    request.session["email_campaign"] = {"id": r.campaign_id, "at": now.isoformat()}
    return HttpResponseRedirect(_safe_target(url, r.campaign_id))


@csrf_exempt  # Gmail/Outlook gửi POST "List-Unsubscribe=One-Click" không có CSRF token
def unsubscribe(request, token):
    r = get_object_or_404(Recipient.objects.select_related("user", "campaign"), token=token)
    done = r.unsubscribed_at is not None
    if request.method == "POST":
        if r.user_id:
            type(r.user).objects.filter(pk=r.user_id).update(marketing_opt_in=False)
        Suppression.objects.get_or_create(email=r.email.lower(), defaults={"campaign": r.campaign})
        if not r.unsubscribed_at:
            r.unsubscribed_at = timezone.now()
            r.save(update_fields=["unsubscribed_at"])
        done = True
    return render(request, "marketing/unsubscribe.html", {"recipient": r, "done": done})
