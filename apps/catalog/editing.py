"""Nghiệp vụ chỉnh sửa sản phẩm ở khu quản trị: phiên bản/màu, thông số, ảnh, nhập giá & tồn từ CSV."""
import csv
import io
import json
from decimal import Decimal

from django.db import transaction

from apps.core.utils import slugify_vi

from .models import Option, OptionColor, ProductImage, ProductSlugRedirect, ProductSpec

LOW_STOCK = 3
SPEC_SEP = "::"


class VariantError(ValueError):
    pass


def variant_payload(product):
    """Dữ liệu ban đầu cho bảng phiên bản (Alpine variantEditor)."""
    if not product or not product.pk:
        return [{"id": None, "name": "", "colors": [{"id": None, "color": "", "hex": "#D6D3CC", "price": "", "compare": "",
                                                    "stock": 0, "sku": "", "is_default": True}]}]
    return [
        {"id": o.pk, "name": o.name, "colors": [
            {"id": c.pk, "color": c.color, "hex": c.color_hex, "price": str(int(c.price)), "compare": str(int(c.compare_price or 0) or ""),
             "stock": c.stock, "sku": c.sku, "is_default": c.is_default}
            for c in o.colors.all() if c.is_active]}
        for o in product.options.filter(is_active=True).prefetch_related("colors")
    ]


def _int(value, label, allow_blank=False):
    value = str(value if value is not None else "").replace(".", "").replace(",", "").strip()
    if value == "" and allow_blank:
        return None
    if not value.lstrip("-").isdigit():
        raise VariantError(f"{label} không hợp lệ.")
    return int(value)


def parse_variants(raw):
    """Kiểm tra dữ liệu bảng phiên bản; trả về danh sách đã chuẩn hoá hoặc raise VariantError."""
    try:
        data = json.loads(raw or "[]")
    except ValueError:
        raise VariantError("Dữ liệu phiên bản không hợp lệ.")
    options, skus = [], set()
    for o in data:
        name = str(o.get("name", "")).strip()[:120]
        if not name:
            raise VariantError("Vui lòng đặt tên cho mọi phiên bản.")
        colors = []
        for c in o.get("colors", []):
            color = str(c.get("color", "")).strip()[:80]
            if not color:
                raise VariantError(f"Phiên bản {name}: vui lòng nhập tên màu.")
            price = _int(c.get("price"), f"Giá bán của {name} · {color}")
            compare = _int(c.get("compare"), f"Giá gốc của {name} · {color}", allow_blank=True)
            stock = _int(c.get("stock") or 0, f"Tồn kho của {name} · {color}")
            if price <= 0:
                raise VariantError(f"Giá bán của {name} · {color} phải lớn hơn 0.")
            if stock < 0:
                raise VariantError(f"Tồn kho của {name} · {color} không được âm.")
            sku = str(c.get("sku", "")).strip().upper()[:60]
            if sku:
                if sku in skus:
                    raise VariantError(f"SKU {sku} bị trùng.")
                skus.add(sku)
            hex_ = str(c.get("hex", "#D6D3CC"))[:9]
            colors.append({"id": c.get("id"), "color": color, "hex": hex_ if hex_.startswith("#") else "#D6D3CC", "price": price,
                           "compare": compare if compare and compare > price else None, "stock": stock, "sku": sku,
                           "is_default": bool(c.get("is_default"))})
        if not colors:
            raise VariantError(f"Phiên bản {name} cần ít nhất một màu.")
        options.append({"id": o.get("id"), "name": name, "colors": colors})
    if not options:
        raise VariantError("Sản phẩm cần ít nhất một phiên bản.")
    return options


def _retire(color):
    """Biến thể đã có đơn hàng thì ẩn, chưa có thì xoá."""
    if color.order_items.exists():
        color.is_active = False
        color.is_default = False
        color.save(update_fields=["is_active", "is_default"])
    else:
        color.delete()


def lock_variants(product):
    """Khóa biến thể trước khi lưu sản phẩm, đúng thứ tự khóa của lúc đặt hàng (biến thể rồi tới sản phẩm)."""
    if product.pk:
        list(OptionColor.objects.select_for_update(of=("self",), no_key=True).filter(option__product=product).order_by("pk"))


@transaction.atomic
def save_variants(product, options):
    existing_opts = {o.pk: o for o in product.options.all()}
    existing_colors = {c.pk: c for c in OptionColor.objects.filter(option__product=product)}
    # SKU không được trùng với biến thể của sản phẩm khác
    for o in options:
        for c in o["colors"]:
            if c["sku"] and OptionColor.objects.filter(sku=c["sku"]).exclude(pk__in=existing_colors).exists():
                raise VariantError(f"SKU {c['sku']} đã được dùng cho sản phẩm khác.")
    # Giải phóng SKU cũ để đổi chéo SKU giữa các biến thể không vướng ràng buộc unique
    for c in existing_colors.values():
        OptionColor.objects.filter(pk=c.pk).update(sku=f"~{c.pk}~{c.sku}"[:60])

    keep_opts, keep_colors, has_default = set(), set(), False
    for oi, o in enumerate(options):
        opt = existing_opts.get(_maybe_int(o["id"])) or Option(product=product)
        opt.name, opt.order, opt.is_active = o["name"], oi, True
        opt.save()
        keep_opts.add(opt.pk)
        for ci, c in enumerate(o["colors"]):
            color = existing_colors.get(_maybe_int(c["id"])) or OptionColor(option=opt)
            moved = color.pk and color.option_id != opt.pk
            if moved:
                color.option = opt
            if not color.pk or moved or color.color != c["color"]:
                color.slug = ""
            color.color, color.color_hex, color.price, color.compare_price = c["color"], c["hex"], Decimal(c["price"]), c["compare"]
            color.stock, color.order, color.is_active = c["stock"], ci, True
            color.is_default = c["is_default"] and not has_default
            has_default = has_default or color.is_default
            color.sku = c["sku"]  # để trống thì model tự sinh SKU
            if not color.slug:
                base = slugify_vi(color.color) or "mau"
                slug, n = base, 1
                while OptionColor.objects.filter(option=opt, slug=slug).exclude(pk=color.pk).exists():
                    n += 1
                    slug = f"{base}-{n}"
                color.slug = slug
            color.save()
            keep_colors.add(color.pk)
    for pk, color in existing_colors.items():
        if pk not in keep_colors:
            if not OptionColor.objects.filter(sku=color.sku).exists():  # trả lại SKU cũ nếu chưa ai dùng
                OptionColor.objects.filter(pk=pk).update(sku=color.sku)
            _retire(OptionColor.objects.get(pk=pk))
    for pk, opt in existing_opts.items():
        if pk not in keep_opts:
            if opt.colors.exists():
                opt.is_active = False
                opt.save(update_fields=["is_active"])
            else:
                opt.delete()
    if not has_default:
        first = OptionColor.objects.filter(option__product=product, is_active=True).order_by("option__order", "order").first()
        if first:
            first.is_default = True
            first.save()


def _maybe_int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def spec_rows(product, category):
    """[(group, [(name, value), ...])] theo mẫu của danh mục + thông số ngoài mẫu đang có."""
    values = {(s.group, s.name): s.value for s in product.specs.all()} if product and product.pk else {}
    rows, seen = [], set()
    for g in (category.spec_template if category else []) or []:
        fields = []
        for f in g.get("fields", []):
            seen.add((g["group"], f["name"]))
            fields.append((f["name"], values.get((g["group"], f["name"]), ""), SPEC_SEP.join(["spec", g["group"], f["name"]])))
        rows.append((g["group"], fields))
    extra = {}
    for (group, name), value in values.items():
        if (group, name) not in seen:
            extra.setdefault(group, []).append((name, value, SPEC_SEP.join(["spec", group, name])))
    return rows, list(extra.items())


def save_specs(product, post):
    for key, value in post.items():
        if not key.startswith("spec" + SPEC_SEP):
            continue
        _, group, name = key.split(SPEC_SEP, 2)
        value = value.strip()
        if value:
            ProductSpec.objects.update_or_create(product=product, group=group[:120], name=name[:120], defaults={"value": value})
        else:
            ProductSpec.objects.filter(product=product, group=group, name=name).delete()


def save_images(product, post, files):
    variants = set(OptionColor.objects.filter(option__product=product).values_list("pk", flat=True))
    order = [int(i) for i in post.get("image_order", "").split(",") if i.isdigit()]
    for img in product.images.all():
        if post.get(f"img-{img.pk}-remove"):
            img.delete()
            continue
        variant = _maybe_int(post.get(f"img-{img.pk}-variant"))
        img.variant_id = variant if variant in variants else None
        img.order = order.index(img.pk) if img.pk in order else 999
        img.save(update_fields=["variant", "order"])
    start = len(order)
    for i, f in enumerate(files.getlist("new_images")):
        if (f.content_type or "").startswith("image/") and f.size <= 5 * 1024 * 1024:
            ProductImage.objects.create(product=product, image=f, order=start + i)


def remember_old_slug(product, old_slug):
    if old_slug and old_slug != product.slug:
        ProductSlugRedirect.objects.filter(slug=product.slug).delete()
        ProductSlugRedirect.objects.update_or_create(slug=old_slug, defaults={"product": product})


def import_prices(file):
    """Cập nhật giá bán, giá gốc, tồn kho theo SKU từ file CSV (cột: SKU, Giá bán, Giá gốc, Tồn kho)."""
    text = file.read().decode("utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text))
    updated, missing, errors = 0, [], []
    for n, row in enumerate(reader, start=1):
        if not row or not row[0].strip() or row[0].strip().lower() == "sku":
            continue
        sku = row[0].strip().upper()
        v = OptionColor.objects.filter(sku__iexact=sku).first()
        if not v:
            missing.append(sku)
            continue
        try:
            if len(row) > 1 and row[1].strip():
                v.price = _int(row[1], "Giá bán")
            if len(row) > 2:
                compare = _int(row[2], "Giá gốc", allow_blank=True)
                v.compare_price = compare if compare and compare > v.price else None
            if len(row) > 3 and row[3].strip():
                v.stock = max(0, _int(row[3], "Tồn kho"))
        except VariantError as e:
            errors.append(f"Dòng {n} ({sku}): {e}")
            continue
        v.save(update_fields=["price", "compare_price", "stock"])
        updated += 1
    return updated, missing, errors
