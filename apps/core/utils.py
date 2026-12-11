import re
import unicodedata

from django.utils.text import slugify


def slugify_vi(value: str) -> str:
    """Tạo slug không dấu cho tiếng Việt: 'Điện thoại' -> 'dien-thoai'."""
    value = (value or "").replace("đ", "d").replace("Đ", "D")
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return slugify(value)


def unique_slug(instance, value, field="slug", queryset=None, max_length=150):
    """Sinh slug duy nhất trong queryset (mặc định cùng model)."""
    base = slugify_vi(value)[: max_length - 6] or "item"
    qs = queryset if queryset is not None else type(instance)._default_manager.all()
    if instance.pk:
        qs = qs.exclude(pk=instance.pk)
    slug, i = base, 2
    while qs.filter(**{field: slug}).exists():
        slug = f"{base}-{i}"
        i += 1
    return slug


def initials(name: str) -> str:
    parts = [p for p in re.split(r"\s+", (name or "").strip()) if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[-2][0] + parts[-1][0]).upper()


def format_vnd(value) -> str:
    try:
        n = int(round(float(value or 0)))
    except (TypeError, ValueError):
        return ""
    s = f"{abs(n):,}".replace(",", ".")
    return f"-{s}đ" if n < 0 else f"{s}đ"
