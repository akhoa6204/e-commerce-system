"""Xử lý nội dung bài viết: lọc HTML an toàn, mục lục, chèn khối sản phẩm có giá cập nhật."""
import math
import re

import nh3
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from apps.core.utils import slugify_vi

TAGS = {"p", "h2", "h3", "h4", "strong", "b", "em", "i", "u", "s", "a", "ul", "ol", "li", "blockquote", "figure",
        "figcaption", "img", "br", "hr", "span", "div", "table", "thead", "tbody", "tr", "th", "td", "mark"}
ATTRS = {
    "*": {"class", "style"},
    "a": {"href", "title", "target"},
    "img": {"src", "alt", "width", "height", "loading"},
    "div": {"data-product", "data-block"},
    "figure": {"data-size"},
    "h2": {"id"}, "h3": {"id"},
    "td": {"colspan", "rowspan"}, "th": {"colspan", "rowspan"},
}
# Chỉ giữ các thuộc tính style an toàn từ trình soạn (màu chữ, nền chữ, phông, cỡ, căn lề).
STYLE_PROPS = {"color", "background-color", "font-family", "font-size", "text-align", "font-weight", "font-style", "text-decoration"}
FONTS = {"Inter", "Noto Serif", "Be Vietnam Pro"}


def _clean_style(value):
    keep = []
    for decl in value.split(";"):
        if ":" not in decl:
            continue
        prop, val = (x.strip() for x in decl.split(":", 1))
        prop = prop.lower()
        if prop not in STYLE_PROPS or re.search(r"url|expression|javascript|[<>]", val, re.I):
            continue
        if prop == "font-family" and val.strip("'\" ").split(",")[0].strip("'\" ") not in FONTS:
            continue
        keep.append(f"{prop}: {val}")
    return "; ".join(keep)


def _attr_filter(tag, attr, value):
    if attr == "style":
        return _clean_style(value) or None
    if attr == "target":
        return "_blank" if value == "_blank" else None
    return value


def clean_html(html):
    return nh3.clean(html or "", tags=TAGS, attributes=ATTRS, attribute_filter=_attr_filter,
                     url_schemes={"http", "https", "mailto"}, link_rel="noopener noreferrer")


def read_minutes(html):
    words = len(strip_tags(html or "").split())
    return max(1, math.ceil(words / 220))


def with_toc(html):
    """Gắn id cho các h2 và trả về (html, [(id, tiêu đề)])."""
    toc, seen = [], set()

    def repl(m):
        attrs, inner = m.group(1), m.group(2)
        text = strip_tags(inner).strip()
        base = slugify_vi(text)[:60] or "muc"
        anchor, n = base, 2
        while anchor in seen:
            anchor, n = f"{base}-{n}", n + 1
        seen.add(anchor)
        toc.append((anchor, text))
        attrs = re.sub(r'\sid="[^"]*"', "", attrs)
        return f'<h2{attrs} id="{anchor}">{inner}</h2>'

    return re.sub(r"<h2([^>]*)>(.*?)</h2>", repl, html or "", flags=re.S), toc


def render_product_blocks(html):
    """Thay <div data-product="slug"></div> bằng thẻ sản phẩm với giá, tồn kho hiện tại."""
    from apps.catalog.models import Product

    slugs = re.findall(r'<div[^>]*data-product="([\w-]+)"[^>]*>.*?</div>', html or "", flags=re.S)
    if not slugs:
        return html
    products = {p.slug: p for p in Product.objects.visible().for_cards().filter(slug__in=slugs)}

    def repl(m):
        p = products.get(m.group(1))
        return render_to_string("news/partials/product_block.html", {"product": p}) if p else ""

    return re.sub(r'<div[^>]*data-product="([\w-]+)"[^>]*>.*?</div>', repl, html, flags=re.S)
