"""Khu quản trị thu cũ đổi mới: phiếu thu, bảng giá thu, mẫu kiểm tra máy."""
import csv
import io
import json
from decimal import Decimal

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.catalog.models import Brand, Category, OptionColor
from apps.orders.models import Order
from apps.orders.staff_views import staff_required

from . import services
from .models import GRADES, CheckItem, CheckOption, DeviceType, TradeBonus, TradeIn, TradePrice

# ---------------------------------------------------------------- Phiếu thu


def _month_stats():
    start = timezone.localtime().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month = TradeIn.objects.filter(created_at__gte=start)
    collected = month.filter(status=TradeIn.Status.COLLECTED)
    decided = month.filter(status__in=[TradeIn.Status.COLLECTED, TradeIn.Status.DECLINED]).count()
    n = collected.count()
    paid = collected.aggregate(s=Sum("offer_price"))["s"] or 0
    orders = Order.objects.filter(tradeins__in=collected).exclude(status=Order.Status.CANCELLED).distinct()
    return {
        "collected": n, "close_rate": round(n * 100 / decided) if decided else 0, "paid": paid, "avg": paid / n if n else 0,
        "bonus": collected.filter(order__isnull=False).aggregate(s=Sum("bonus"))["s"] or 0,
        "orders": orders.count(), "order_revenue": orders.aggregate(s=Sum("total"))["s"] or 0,
    }


@staff_required
def slip_list(request):
    p = request.GET
    qs = TradeIn.objects.select_related("device_type", "order").order_by("-created_at")
    if p.get("q"):
        q = p["q"].strip()
        qs = qs.filter(Q(code__icontains=q) | Q(phone__icontains=q.replace(" ", "")) | Q(full_name__icontains=q)
                       | Q(model_name__icontains=q) | Q(info__imei__icontains=q) | Q(info__serial__icontains=q))
    if p.get("loai"):
        qs = qs.filter(device_type__slug=p["loai"])
    if p.get("nguon"):
        qs = qs.filter(channel=p["nguon"])
    counts = dict(qs.values_list("status").annotate(n=Count("id")).values_list("status", "n"))
    tab = p.get("status", "")
    tabs = [("", "Tất cả", sum(counts.values()))] + [(k, label, counts.get(k, 0)) for k, label in TradeIn.Status.choices if k != "cancelled" or counts.get(k)]
    if tab:
        qs = qs.filter(status=tab)
    return render(request, "tradein/staff/list.html", {
        "page": Paginator(qs, 20).get_page(p.get("page")), "tabs": tabs, "tab": tab, "params": p, "stats": _month_stats(),
        "types": DeviceType.objects.all(), "channels": TradeIn.Channel.choices, "now_ymd": timezone.localdate().strftime("%Y%m%d"),
    })


def _slip_state(data, slip=None):
    """Trạng thái phiếu từ dữ liệu form (hoặc phiếu đã lưu): loại máy, hãng, dòng máy, mục kiểm tra, máy mới, tiền."""
    types = list(DeviceType.objects.filter(is_active=True))
    def pick(seq, key, default=None):
        return next((x for x in seq if str(x.pk) == str(key)), default)
    device_type = pick(types, data.get("device_type"), slip.device_type if slip else (types[0] if types else None))
    rows_all = list(TradePrice.objects.filter(device_type=device_type, is_active=True).select_related("brand")) if device_type else []
    brands = sorted({r.brand for r in rows_all}, key=lambda b: b.name)
    brand = pick(brands, data.get("brand"), slip.brand if slip and slip.device_type_id == getattr(device_type, "pk", None) else None)
    rows = [r for r in rows_all if not brand or r.brand_id == brand.pk]
    row = pick(rows, data.get("price_row"), slip.price_row if slip and slip.price_row in rows else None)
    if row and not brand:
        brand = row.brand
    items = services.check_items_for(device_type, brand) if device_type else []
    selections = {}
    for item in items:
        raw = data.get(f"chk-{item.pk}")
        if raw and str(raw).isdigit():
            selections[item.pk] = int(raw)
    valuation = services.evaluate(row, items, selections)
    new_variants = (OptionColor.objects.filter(is_active=True, option__is_active=True, option__product__is_active=True,
                                               option__product__category=device_type.category)
                    .select_related("option__product").order_by("-price")[:200]) if device_type and device_type.category_id else []
    new_variant = pick(new_variants, data.get("new_variant"))
    bonus = services.bonus_for(device_type.category, new_variant.price if new_variant else None) if device_type and device_type.category_id else None
    credit = valuation.offer_price + (bonus.amount if bonus and new_variant else 0)
    info = {f["key"]: data.get(f"info-{f['key']}", "") for f in (device_type.info_fields if device_type else [])}
    info["verified"] = bool(data.get("info-verified"))
    return {
        "types": types, "device_type": device_type, "brands": brands, "brand": brand, "rows": rows, "row": row, "items": items,
        "selections": selections, "valuation": valuation, "new_variants": new_variants, "new_variant": new_variant, "bonus": bonus,
        "credit": credit, "pay_more": max(new_variant.price - credit, 0) if new_variant else None, "info": info,
        "deduct_lines": [r for r in valuation.results if r["amount"]], "remaining": len(items) - len(valuation.results),
    }


def _slip_data(slip):
    """Dữ liệu form dựng lại từ phiếu đã lưu (để hiển thị lại các lựa chọn)."""
    data = {"device_type": slip.device_type_id, "brand": slip.brand_id or "", "price_row": slip.price_row_id or "",
            "new_variant": slip.new_variant_id or "", "full_name": slip.full_name, "phone": slip.phone, "channel": slip.channel, "note": slip.note}
    for k, v in (slip.info or {}).items():
        data[f"info-{k}"] = "on" if k == "verified" and v else v
    items = services.check_items_for(slip.device_type, slip.brand)
    by_name = {r["item"]: r["option"] for r in slip.results or []}
    for item in items:
        opt = next((o for o in item.options.all() if o.label == by_name.get(item.name)), None)
        if opt:
            data[f"chk-{item.pk}"] = opt.pk
    return data


@staff_required
def slip_edit(request, code=None):
    slip = get_object_or_404(TradeIn.objects.select_related("device_type", "brand", "order"), code=code) if code else None
    data = request.POST if request.method == "POST" else (_slip_data(slip) if slip else request.GET)
    state = _slip_state(data, slip)
    action = request.POST.get("action") if request.method == "POST" else None
    if action and action != "recalc":
        errors = []
        if not data.get("full_name", "").strip() or not data.get("phone", "").strip():
            errors.append("Nhập họ tên và số điện thoại khách.")
        if not state["row"] and not data.get("model_name", "").strip():
            errors.append("Chọn dòng máy trong bảng giá.")
        if action in ("accept", "quote") and not state["valuation"].complete:
            errors.append("Kiểm tra đủ các mục tình trạng trước khi báo giá.")
        if action == "accept" and state["valuation"].rejected:
            errors.append("Máy thuộc diện không thu: " + ", ".join(state["valuation"].reject_reasons))
        if errors and action not in ("decline", "cancel", "save"):
            for e in errors:
                messages.error(request, e)
        else:
            slip = _save_slip(request, slip, state, action)
            if action == "accept" and slip.new_variant_id:
                pos = request.session.setdefault("pos", {"cart": {}, "customer": None, "coupon": "", "held": []})
                pos.update(cart={str(slip.new_variant_id): 1}, customer={"name": slip.full_name, "phone": slip.phone}, tradein=slip.code)
                request.session.modified = True
                messages.success(request, f"Đã chuyển phiếu {slip.code} sang bán tại quầy. Tiền thu máy cũ đã trừ vào đơn.")
                return redirect("staff_orders:pos")
            return redirect("staff_tradein:slip", code=slip.code)
    ctx = {"slip": slip, "data": data, **state, "channels": TradeIn.Channel.choices,
           "is_htmx": request.headers.get("HX-Request") == "true"}
    if ctx["is_htmx"]:
        return render(request, "tradein/staff/partials/slip_form.html", ctx)
    return render(request, "tradein/staff/slip.html", ctx)


@transaction.atomic
def _save_slip(request, slip, state, action):
    v, row = state["valuation"], state["row"]
    p = request.POST
    slip = slip or TradeIn(code=services.generate_code(), created_by=request.user, channel=TradeIn.Channel.COUNTER)
    slip.full_name, slip.phone = p.get("full_name", "").strip()[:150], p.get("phone", "").strip()[:20]
    slip.channel = p.get("channel") if p.get("channel") in dict(TradeIn.Channel.choices) else slip.channel
    slip.device_type, slip.brand, slip.price_row = state["device_type"], state["brand"], row
    slip.model_name = row.model_name if row else p.get("model_name", "")[:120]
    slip.variant = row.variant if row else p.get("variant", "")[:60]
    slip.info, slip.results, slip.grade = state["info"], v.results, v.grade if v.results else ""
    slip.base_price, slip.deductions, slip.offer_price = v.base_price, v.deductions, v.offer_price
    slip.bonus = state["bonus"].amount if state["bonus"] else 0
    slip.bonus_label = state["bonus"].label if state["bonus"] else ""
    slip.new_variant, slip.note = state["new_variant"], p.get("note", "")[:1000]
    if action in ("quote", "save") and slip.status == TradeIn.Status.PENDING and v.complete and row:
        slip.status = TradeIn.Status.QUOTED
    elif action == "quote":
        slip.status = TradeIn.Status.QUOTED
    elif action == "accept":
        slip.status = TradeIn.Status.QUOTED if slip.new_variant_id else TradeIn.Status.COLLECTED
        if not slip.new_variant_id:
            slip.collected_at = timezone.now()
    elif action == "decline":
        slip.status = TradeIn.Status.DECLINED
    elif action == "cancel":
        slip.status = TradeIn.Status.CANCELLED
    slip.save()
    label = {"quote": "Đã lưu báo giá", "save": "Đã lưu phiếu", "decline": "Đã ghi nhận khách không đồng ý", "cancel": "Đã huỷ phiếu",
             "accept": "Đã thu máy, trả khách " + f"{int(slip.offer_price):,}đ".replace(",", ".")}[action]
    if not (action == "accept" and slip.new_variant_id):
        messages.success(request, f"{label} {slip.code}.")
    return slip


@staff_required
def slip_print(request, code):
    slip = get_object_or_404(TradeIn.objects.select_related("device_type", "new_variant__option__product"), code=code)
    return render(request, "tradein/staff/print.html", {"slip": slip, "deduct_lines": [r for r in slip.results if r.get("amount")]})


# ---------------------------------------------------------------- Bảng giá thu

def _money(v):
    v = str(v or "").replace(".", "").replace(",", "").replace("đ", "").strip()
    return Decimal(v) if v.isdigit() else None


@staff_required
def price_list(request):
    p = request.GET
    qs = TradePrice.objects.select_related("device_type", "brand").order_by("device_type__order", "brand__name", "-price_a")
    if p.get("q"):
        qs = qs.filter(model_name__icontains=p["q"].strip())
    if p.get("hang"):
        qs = qs.filter(brand__slug=p["hang"])
    if p.get("loai"):
        qs = qs.filter(device_type__slug=p["loai"])
    if request.method == "POST":
        return _save_prices(request)
    types = DeviceType.objects.annotate(n_items=Count("check_items", filter=Q(check_items__brand__isnull=True)))
    return render(request, "tradein/staff/prices.html", {
        "rows": qs, "params": p, "types": types, "brands": Brand.objects.filter(pk__in=TradePrice.objects.values("brand")).order_by("name"),
        "all_brands": Brand.objects.order_by("name"), "bonuses": TradeBonus.objects.select_related("category"),
        "categories": Category.objects.order_by("order"), "last_update": TradePrice.objects.order_by("-updated_at").values_list("updated_at", flat=True).first(),
        "total": TradePrice.objects.count(),
    })


@transaction.atomic
def _save_prices(request):
    p = request.POST
    changed = 0
    for row in TradePrice.objects.filter(pk__in=[int(i) for i in p.getlist("row") if i.isdigit()]):
        if p.get(f"del-{row.pk}"):
            row.delete()
            changed += 1
            continue
        a, b, c = (_money(p.get(f"{g}-{row.pk}")) for g in "abc")
        if None in (a, b, c):
            continue
        if (a, b, c) != (row.price_a, row.price_b, row.price_c):
            row.price_a, row.price_b, row.price_c = a, b, c
            row.save()
            changed += 1
    name = p.get("new-model", "").strip()
    if name:
        dt = DeviceType.objects.filter(pk=p.get("new-type") or 0).first()
        brand = Brand.objects.filter(pk=p.get("new-brand") or 0).first()
        a, b, c = (_money(p.get(f"new-{g}")) for g in "abc")
        if dt and brand and None not in (a, b, c):
            TradePrice.objects.update_or_create(device_type=dt, model_name=name[:120], variant=p.get("new-variant", "").strip()[:60],
                                                defaults={"brand": brand, "price_a": a, "price_b": b, "price_c": c, "is_active": True})
            changed += 1
        else:
            messages.error(request, "Dòng máy mới cần đủ loại máy, hãng và giá ba loại.")
    for bonus in TradeBonus.objects.all():
        amount, min_price = _money(p.get(f"bonus-{bonus.pk}")), _money(p.get(f"bonus-min-{bonus.pk}"))
        if p.get(f"bonus-del-{bonus.pk}"):
            bonus.delete()
        elif amount is not None and (amount, min_price or 0) != (bonus.amount, bonus.min_price):
            bonus.amount, bonus.min_price = amount, min_price or 0
            bonus.save()
    if p.get("bonus-new-label", "").strip() and _money(p.get("bonus-new-amount")) is not None and p.get("bonus-new-category"):
        TradeBonus.objects.create(label=p["bonus-new-label"].strip()[:120], category_id=p["bonus-new-category"],
                                  min_price=_money(p.get("bonus-new-min")) or 0, amount=_money(p["bonus-new-amount"]))
    messages.success(request, f"Đã lưu bảng giá ({changed} dòng thay đổi).")
    return redirect(request.get_full_path())


@staff_required
@require_POST
def price_import(request):
    """CSV: Loại máy, Hãng, Dòng máy, Dung lượng, Loại A, Loại B, Loại C"""
    f = request.FILES.get("file")
    if not f:
        return redirect("staff_tradein:prices")
    types = {t.name.lower(): t for t in DeviceType.objects.all()} | {t.slug: t for t in DeviceType.objects.all()}
    brands = {b.name.lower(): b for b in Brand.objects.all()} | {b.slug: b for b in Brand.objects.all()}
    done, skipped = 0, []
    for n, row in enumerate(csv.reader(io.StringIO(f.read().decode("utf-8-sig", errors="replace"))), start=1):
        if len(row) < 7 or row[0].strip().lower() in ("loại máy", "loai may"):
            continue
        dt, brand = types.get(row[0].strip().lower()), brands.get(row[1].strip().lower())
        prices = [_money(x) for x in row[4:7]]
        if not dt or not brand or None in prices or not row[2].strip():
            skipped.append(str(n))
            continue
        TradePrice.objects.update_or_create(device_type=dt, model_name=row[2].strip()[:120], variant=row[3].strip()[:60],
                                            defaults={"brand": brand, "price_a": prices[0], "price_b": prices[1], "price_c": prices[2], "is_active": True})
        done += 1
    messages.success(request, f"Đã nhập {done} dòng máy." + (f" Bỏ qua dòng {', '.join(skipped)} (thiếu hoặc sai dữ liệu)." if skipped else ""))
    return redirect("staff_tradein:prices")


# ---------------------------------------------------------------- Mẫu kiểm tra

def _items_payload(items):
    return [{"id": i.pk, "name": i.name, "hint": i.hint, "replaces": i.replaces_id,
             "options": [{"id": o.pk, "label": o.label, "action": o.action, "amount": int(o.amount), "grade": o.grade} for o in i.options.all()]}
            for i in items]


@staff_required
def checks(request):
    types = list(DeviceType.objects.order_by("order", "name"))
    dt = next((t for t in types if str(t.pk) == request.GET.get("loai")), types[0] if types else None)
    brand = Brand.objects.filter(pk=request.GET.get("hang") or 0).first()
    if request.method == "POST" and dt:
        try:
            _save_items(dt, brand, json.loads(request.POST.get("items", "[]")))
        except (ValueError, KeyError, TypeError):
            messages.error(request, "Dữ liệu mẫu kiểm tra không hợp lệ.")
        else:
            messages.success(request, f"Đã lưu mẫu kiểm tra {dt.name}{' · ' + brand.name if brand else ''}.")
        return redirect(request.get_full_path())
    tree = []
    for t in types:
        brand_counts = (CheckItem.objects.filter(device_type=t, brand__isnull=False).values("brand", "brand__name")
                        .annotate(n=Count("id")).order_by("brand__name"))
        tree.append((t, t.check_items.filter(brand__isnull=True).count(), brand_counts))
    common = list(CheckItem.objects.filter(device_type=dt, brand__isnull=True).prefetch_related("options")) if dt else []
    own = list(CheckItem.objects.filter(device_type=dt, brand=brand).prefetch_related("options")) if dt and brand else []
    replaced = {i.replaces_id for i in own if i.replaces_id}
    return render(request, "tradein/staff/checks.html", {
        "types": types, "tree": tree, "dt": dt, "brand": brand, "actions": CheckOption.Action.choices, "grades": GRADES,
        "items_json": json.dumps(_items_payload(own if brand else common)), "common": common, "replaced": replaced,
        "common_json": json.dumps(_items_payload(common)), "brands": Brand.objects.order_by("name"),
        "categories": Category.objects.order_by("order"),
        "suggestions": ["Mặt kính", "Vỏ, viền", "Pin", "Cảm biến", "Dây đeo", "Tài khoản đã gỡ"],
    })


@transaction.atomic
def _save_items(dt, brand, data):
    keep = []
    existing = {i.pk: i for i in CheckItem.objects.filter(device_type=dt, brand=brand)}
    common_ids = set(CheckItem.objects.filter(device_type=dt, brand__isnull=True).values_list("pk", flat=True))
    for order, it in enumerate(data):
        name = str(it.get("name", "")).strip()[:120]
        if not name:
            continue
        item = existing.get(it.get("id")) or CheckItem(device_type=dt, brand=brand)
        item.name, item.hint, item.order = name, str(it.get("hint", ""))[:160], order
        item.replaces_id = it.get("replaces") if brand and it.get("replaces") in common_ids else None
        item.save()
        keep.append(item.pk)
        opt_keep = []
        old_opts = {o.pk: o for o in item.options.all()}
        for j, o in enumerate(it.get("options", [])):
            label = str(o.get("label", "")).strip()[:80]
            if not label:
                continue
            opt = old_opts.get(o.get("id")) or CheckOption(item=item)
            opt.label, opt.order = label, j
            opt.action = o.get("action") if o.get("action") in dict(CheckOption.Action.choices) else "none"
            opt.amount = (_money(o.get("amount")) or 0) if opt.action == "deduct" else 0
            opt.grade = o.get("grade") if o.get("grade") in "ABC" and o.get("grade") else "A"
            opt.save()
            opt_keep.append(opt.pk)
        item.options.exclude(pk__in=opt_keep).delete()
    CheckItem.objects.filter(device_type=dt, brand=brand).exclude(pk__in=keep).delete()


@staff_required
@require_POST
def device_type_save(request):
    pk = request.POST.get("pk")
    dt = DeviceType.objects.filter(pk=pk).first() if pk else DeviceType(order=DeviceType.objects.count() + 1)
    name = request.POST.get("name", "").strip()
    if not name:
        messages.error(request, "Nhập tên loại máy.")
        return redirect("staff_tradein:checks")
    from apps.core.utils import unique_slug
    dt.name = name[:80]
    dt.slug = dt.slug or unique_slug(dt, name, max_length=80)
    dt.category = Category.objects.filter(pk=request.POST.get("category") or 0).first()
    dt.is_active = bool(request.POST.get("is_active"))
    labels = [x.strip() for x in request.POST.get("info_fields", "").split(",") if x.strip()]
    if labels:
        from apps.core.utils import slugify_vi
        old = {f["label"]: f for f in dt.info_fields or []}
        dt.info_fields = [old.get(l) or {"key": slugify_vi(l).replace("-", "_")[:30], "label": l} for l in labels]
    dt.save()
    messages.success(request, f"Đã lưu loại máy {dt.name}.")
    return redirect(f"/quan-tri/thu-cu/mau-kiem-tra/?loai={dt.pk}")
