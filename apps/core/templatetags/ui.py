"""Filter và tag dùng chung cho mọi template (được nạp sẵn qua TEMPLATES.builtins)."""
from urllib.parse import urlencode

from django import template

from apps.core.utils import format_vnd, initials as _initials

register = template.Library()


@register.filter
def vnd(value):
    """12000000 -> 12.000.000đ"""
    return format_vnd(value)


@register.filter
def num(value):
    try:
        return f"{int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return value


@register.filter
def initials(value):
    return _initials(str(value or ""))


@register.filter
def get_item(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None


@register.filter
def stars(value):
    """4 -> '★★★★☆'"""
    try:
        n = max(0, min(5, int(round(float(value)))))
    except (TypeError, ValueError):
        n = 0
    return "★" * n + "☆" * (5 - n)


@register.filter
def percent_of(part, whole):
    try:
        return round(float(part) * 100 / float(whole)) if float(whole) else 0
    except (TypeError, ValueError):
        return 0


@register.simple_tag(takes_context=True)
def qs(context, **kwargs):
    """Giữ query string hiện tại và thay một số tham số: {% qs page=2 %}"""
    params = context["request"].GET.copy()
    for k, v in kwargs.items():
        if v in (None, ""):
            params.pop(k, None)
        else:
            params[k] = v
    return "?" + urlencode(params, doseq=True) if params else "?"


@register.simple_tag(takes_context=True)
def active(context, *prefixes, css="is-active"):
    """Trả về css nếu đường dẫn hiện tại bắt đầu bằng một trong các prefix."""
    path = context["request"].path
    return css if any(path.startswith(p) for p in prefixes if p) else ""


@register.filter
def startswith(value, prefix):
    return str(value or "").startswith(str(prefix or ""))


@register.filter
def split_csv(value):
    return [v.strip() for v in str(value).split(",")]


@register.filter
def split_rows(value, sep=";"):
    """'a|b;c|d' -> [['a','b'], ['c','d']] để viết dữ liệu tĩnh ngắn gọn trong template."""
    return [row.split("|") for row in str(value).split(sep) if row]


@register.filter
def short_vnd(value):
    """Số tiền rút gọn cho trục biểu đồ, thẻ số liệu: 35tr, 1,2 tỷ, 800k."""
    try:
        v = float(value or 0)
    except (TypeError, ValueError):
        return value
    if v >= 1_000_000_000:
        return f"{v / 1_000_000_000:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " tỷ"
    if v >= 1_000_000:
        return f"{v / 1_000_000:.1f}".rstrip("0").rstrip(".").replace(".", ",") + "tr"
    if v >= 1000:
        return f"{v / 1000:.0f}k"
    return f"{v:.0f}"


@register.filter
def ago(value):
    """Khoảng thời gian đã qua bằng tiếng Việt: 42 phút, 3 giờ, 2 ngày."""
    from django.utils import timezone

    if not value:
        return ""
    secs = max(0, int((timezone.now() - value).total_seconds()))
    if secs < 60:
        return "vừa xong"
    for size, unit in ((86400, "ngày"), (3600, "giờ"), (60, "phút")):
        if secs >= size:
            return f"{secs // size} {unit}"
    return ""


@register.filter
def mask_phone(value):
    """0903123218 -> 0903 ••• 218 (ẩn bớt số điện thoại trên danh sách)."""
    digits = "".join(c for c in str(value or "") if c.isdigit())
    return f"{digits[:4]} ••• {digits[-3:]}" if len(digits) >= 8 else value


@register.filter(name="mask_email")
def mask_email_filter(value):
    from apps.accounts.services import mask_email

    return mask_email(str(value or "")) if value else ""


@register.simple_tag
def asset(path):
    """URL tĩnh kèm ?v=<mtime> để trình duyệt tải lại CSS/JS mỗi khi file đổi."""
    from django.contrib.staticfiles import finders
    from django.templatetags.static import static
    import os

    url = static(path)
    found = finders.find(path)
    if found:
        url += f"?v={int(os.path.getmtime(found))}"
    return url


@register.simple_tag
def style(*parts):
    """Sinh cả thuộc tính style từ các mảnh nối lại: {% style "width:" row.pct "%" %} -> style="width:62%".

    Viết thẳng style="width: {{ x }}%" khiến VS Code đọc phần {{ }} như CSS và báo lỗi
    "at-rule or selector expected"; tag này để giá trị động nằm ngoài thuộc tính style.
    Giá trị được escape nên không phá được thuộc tính."""
    from django.utils.html import format_html

    return format_html(' style="{}"', "".join("" if p is None else str(p) for p in parts))
