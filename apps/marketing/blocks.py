"""Khối nội dung email (trình dựng kéo thả) và cách dựng HTML cho từng người nhận.

Mỗi khối là một dict {"type": ..., ...thuộc tính}. Dữ liệu động (giá, tồn kho, mã giảm giá, bài viết)
được lấy đúng lúc gửi, nên email luôn khớp với cửa hàng.
"""
import re
from django.core import signing
from django.db.models import F
from django.template.loader import render_to_string
from django.urls import reverse

from apps.core.emails import absolute_url

BLOCK_TYPES = [
    ("banner", "Banner"), ("coupon", "Mã giảm giá"), ("products", "Sản phẩm"), ("posts", "Bài viết tin tức"),
    ("perks", "2 ô ưu đãi"), ("text", "Đoạn chữ"), ("image", "Ảnh"), ("button", "Nút bấm"), ("spacer", "Khoảng trống"),
]
PRODUCT_RULES = [("manual", "Chọn tay"), ("deals", "Giảm sâu nhất"), ("bestsellers", "Bán chạy"), ("new", "Mới về")]


def default_block(kind):
    return {
        "banner": {"type": "banner", "eyebrow": "Ưu đãi tuần này", "title": "Tiêu đề chương trình", "title2": "", "text": "",
                   "cta": "Xem ngay", "url": "/khuyen-mai/", "bg": "#111111", "image": ""},
        "coupon": {"type": "coupon", "promotion": None, "note": ""},
        "products": {"type": "products", "title": "Gợi ý cho bạn", "rule": "deals", "ids": [], "count": 4, "show_compare": True,
                     "show_badge": True, "show_button": True},
        "posts": {"type": "posts", "title": "Tin mới từ Pixel House", "count": 2},
        "perks": {"type": "perks", "cells": [
            {"eyebrow": "Học sinh, sinh viên", "title": "Giảm thêm 5% khi mua laptop", "cta": "Xác thực ngay", "url": "/khuyen-mai/", "bg": "#EDE7DD"},
            {"eyebrow": "Thu cũ đổi mới", "title": "Trợ giá đến 2.000.000đ khi lên đời", "cta": "Ước tính giá máy cũ", "url": "/thu-cu-doi-moi/", "bg": "#E6EEE9"}]},
        "text": {"type": "text", "text": "Chào {tên khách},\n\nNhập nội dung ở đây.", "align": "left"},
        "image": {"type": "image", "src": "", "alt": "", "url": ""},
        "button": {"type": "button", "label": "Mua ngay", "url": "/", "align": "center"},
        "spacer": {"type": "spacer", "height": 24},
    }[kind]


def is_dark(hex_color):
    try:
        r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    except (ValueError, TypeError):
        return False
    return 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.45


def _products(block):
    from apps.catalog.models import Product

    qs = Product.objects.visible().for_cards()
    n = max(1, min(int(block.get("count") or 4), 8))
    if block.get("rule") == "manual":
        ids = [int(i) for i in block.get("ids", []) if str(i).isdigit()]
        by_id = {p.pk: p for p in qs.filter(pk__in=ids)}
        products = [by_id[i] for i in ids if i in by_id]
    elif block.get("rule") == "bestsellers":
        products = list(qs.order_by("-sold_count")[:n * 2])
    elif block.get("rule") == "new":
        products = list(qs.order_by("-created_at")[:n * 2])
    else:
        products = sorted(qs.filter(options__colors__compare_price__gt=F("options__colors__price")).distinct()[:40],
                          key=lambda p: -(p.card_variant.discount_amount / p.card_variant.compare_price if p.card_variant and p.card_variant.compare_price else 0))
    rows = []
    for p in products:
        v = p.card_variant
        if not v or (v.stock <= 0 and block.get("rule") != "manual"):
            continue
        pct = int(round(v.discount_amount * 100 / v.compare_price)) if v.compare_price and v.discount_amount else 0
        rows.append({"name": p.name, "url": p.get_absolute_url(), "price": v.price, "compare": v.compare_price if v.discount_amount else None,
                     "pct": pct, "image": absolute_url(p.card_image.url) if p.card_image else "", "stock": v.stock})
        if len(rows) >= n:
            break
    return rows


def _coupon(block):
    from apps.promotions.models import Promotion

    promo = Promotion.objects.filter(pk=block.get("promotion") or 0).first()
    if not promo:
        return None
    return {"code": promo.code or "", "amount": promo.amount_label, "text": promo.discount_text, "condition": promo.condition_text,
            "ends": promo.ends_at, "url": promo.url}


def _posts(block):
    from apps.news.models import Post

    n = max(1, min(int(block.get("count") or 2), 4))
    return [{"title": p.title, "excerpt": p.excerpt, "url": p.get_absolute_url(), "image": absolute_url(p.cover.url) if p.cover else "",
             "bg": p.cover_bg} for p in Post.objects.published().order_by("-published_at")[:n]]


def resolve(blocks):
    """Thêm dữ liệu động vào từng khối để render."""
    out = []
    for b in blocks or []:
        b = dict(b)
        t = b.get("type")
        if t == "banner":
            b["dark"] = is_dark(b.get("bg", "#111111"))
        elif t == "products":
            b["items"] = _products(b)
        elif t == "coupon":
            b["coupon"] = _coupon(b)
        elif t == "posts":
            b["items"] = _posts(b)
        elif t == "perks":
            b["cells"] = [{**c, "dark": is_dark(c.get("bg", "#F3F2EF"))} for c in b.get("cells", [])[:2]]
        elif t == "text":
            b["paragraphs"] = [p.strip() for p in str(b.get("text", "")).split("\n\n") if p.strip()]
        out.append(b)
    return out


def personalize(text, name):
    first = (name or "").split()[-1] if name else "bạn"
    return str(text or "").replace("{tên khách}", first)


def render_campaign(campaign, recipient=None, preview=False, editor=False):
    """HTML email hoàn chỉnh. recipient=None: bản xem trước (link không theo dõi)."""
    name = recipient.name if recipient else "Minh Anh"
    ctx = {
        "campaign": campaign, "blocks": resolve(campaign.blocks), "accent": campaign.accent or "#B42318",
        "first_name": personalize("{tên khách}", name), "preheader": personalize(campaign.preheader, name),
        "unsubscribe_url": absolute_url(reverse("marketing:unsubscribe", args=[recipient.token])) if recipient else "#",
        "editor": editor, "preview": preview,
    }
    html = render_to_string("emails/campaign.html", {**ctx, "STORE": _store(), "SITE_URL": absolute_url("").rstrip("/")})
    html = html.replace("{tên khách}", ctx["first_name"])
    html = _absolutize(html)
    if recipient:
        html = _track_links(html, recipient)
        pixel = absolute_url(reverse("marketing:open", args=[recipient.token]))
        html = html.replace("</body>", f'<img src="{pixel}" width="1" height="1" alt="" style="display:block;border:0;"></body>')
    return html


def _absolutize(html):
    """Email không hiểu link tương đối: thêm tên miền cho href/src bắt đầu bằng '/'."""
    base = absolute_url("").rstrip("/")
    return re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{base}/', html)


def render_canvas(blocks, accent):
    """Phần thân email cho trình dựng kéo thả (không có <html>, có khung chọn khối)."""
    return render_to_string("marketing/staff/partials/canvas.html", {
        "blocks": resolve(blocks), "accent": accent or "#B42318", "editor": True, "STORE": _store(),
        "SITE_URL": absolute_url("").rstrip("/"),
    }).replace("{tên khách}", "Anh")


def _store():
    from django.conf import settings

    return settings.STORE


def _track_links(html, recipient):
    unsub = reverse("marketing:unsubscribe", args=[recipient.token])

    def repl(m):
        url = m.group(1)
        if unsub in url or url.startswith(("mailto:", "#")):
            return m.group(0)
        signed = signing.dumps(url, salt="email-click", compress=True)
        return f'href="{absolute_url(reverse("marketing:click", args=[recipient.token]))}?u={signed}"'

    return re.sub(r'href="([^"]+)"', repl, html)


def from_promotion(promo):
    """Dựng sẵn bố cục email từ một chương trình khuyến mãi."""
    blocks = [{**default_block("banner"), "eyebrow": promo.eyebrow or promo.tag or "Khuyến mãi", "title": promo.title, "title2": "",
               "text": promo.description, "cta": promo.cta_label or "Xem chi tiết", "url": promo.url,
               "bg": promo.bg_color if promo.bg_color and promo.bg_color.upper() != "#F3F2EF" else "#111111",
               "image": absolute_url(promo.banner_image.url) if promo.banner_mode == "image" and promo.banner_image else ""}]
    if promo.kind == promo.Kind.COUPON:
        blocks.append({**default_block("coupon"), "promotion": promo.pk})
    ids = list(promo.products.values_list("pk", flat=True)[:4])
    blocks.append({**default_block("products"), "title": "Giảm sâu nhất hôm nay", "rule": "manual" if ids else "deals", "ids": ids})
    blocks.append(default_block("perks"))
    return blocks


def summary(block):
    """Mô tả ngắn một khối cho danh sách bố cục."""
    t = block.get("type")
    if t == "banner":
        return block.get("title") or "Banner"
    if t == "coupon":
        c = _coupon(block)
        return f"{c['code']} · {c['text']}" if c else "Chưa chọn mã"
    if t == "products":
        n = len(block.get("ids", [])) if block.get("rule") == "manual" else block.get("count", 4)
        return f"{n} sản phẩm · {dict(PRODUCT_RULES).get(block.get('rule'), '')}"
    if t == "posts":
        return f"{block.get('count', 2)} bài mới nhất"
    if t == "perks":
        return " · ".join(c.get("eyebrow", "") for c in block.get("cells", []))
    if t == "text":
        return str(block.get("text", ""))[:60]
    if t == "button":
        return block.get("label", "")
    if t == "image":
        return block.get("alt") or "Ảnh"
    return f"{block.get('height', 24)}px"
