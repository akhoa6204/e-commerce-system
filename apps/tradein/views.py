from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.models import Brand

from . import services
from .forms import BookingForm
from .models import DeviceType, TradeBonus, TradeIn, TradePrice

SESSION_KEY = "tradein_codes"


def _state(data):
    """Đọc lựa chọn hiện tại của khách từ GET/POST: loại máy, hãng, dòng máy, kết quả kiểm tra."""
    types = list(DeviceType.objects.filter(is_active=True, prices__is_active=True).distinct())
    device_type = next((t for t in types if t.slug == data.get("loai")), types[0] if types else None)
    prices = TradePrice.objects.filter(device_type=device_type, is_active=True).select_related("brand") if device_type else TradePrice.objects.none()
    brands = list(Brand.objects.filter(pk__in=prices.values("brand")).order_by("name"))
    brand = next((b for b in brands if b.slug == data.get("hang")), None)
    rows = [p for p in prices if not brand or p.brand_id == brand.pk]
    row = next((p for p in rows if str(p.pk) == data.get("may")), None)
    if row and not brand:
        brand = row.brand
    items = services.check_items_for(device_type, brand) if device_type and row else []
    selections = {}
    for item in items:
        raw = data.get(f"c{item.pk}")
        if raw and raw.isdigit():
            selections[item.pk] = int(raw)
    valuation = services.evaluate(row, items, selections) if row else None
    bonus = services.bonus_for(device_type.category) if device_type and device_type.category_id else None
    return {"types": types, "device_type": device_type, "brands": brands, "brand": brand, "rows": rows, "row": row,
            "items": items, "selections": selections, "valuation": valuation, "bonus": bonus}


def estimate(request):
    data = request.POST if request.method == "POST" else request.GET
    ctx = _state(data)
    user = request.user if request.user.is_authenticated else None
    ctx["form"] = BookingForm(initial={"full_name": user.full_name if user else "", "phone": user.phone if user else ""})
    ctx["bonuses"] = TradeBonus.objects.select_related("category")
    ctx["crumbs"] = [("Trang chủ", "/"), ("Khuyến mãi", "/khuyen-mai/"), ("Thu cũ đổi mới", None)]
    if request.headers.get("HX-Request"):
        ctx["is_htmx"] = True
        return render(request, "tradein/partials/estimator.html", ctx)
    return render(request, "tradein/estimate.html", ctx)


@require_POST
def book(request):
    ctx = _state(request.POST)
    form = BookingForm(request.POST)
    v = ctx["valuation"]
    if not ctx["row"]:
        messages.error(request, "Vui lòng chọn dòng máy cần định giá.")
        return redirect("tradein:estimate")
    if not form.is_valid():
        ctx.update(form=form, bonuses=TradeBonus.objects.select_related("category"), booking_open=True,
                   crumbs=[("Trang chủ", "/"), ("Thu cũ đổi mới", None)])
        return render(request, "tradein/estimate.html", ctx, status=400)
    d = form.cleaned_data
    tradein = services.create_tradein(
        device_type=ctx["device_type"], brand=ctx["brand"], price_row=ctx["row"], valuation=v,
        channel=TradeIn.Channel.ONLINE, user=request.user if request.user.is_authenticated else None,
        full_name=d["full_name"], phone=d["phone"], store=d["store"], appointment_at=d["appointment_at"], note=d["note"])
    request.session[SESSION_KEY] = request.session.get(SESSION_KEY, [])[-9:] + [tradein.code]
    return redirect("tradein:booked", code=tradein.code)


def booked(request, code):
    tradein = get_object_or_404(TradeIn.objects.select_related("device_type"), code=code)
    owner = request.user.is_authenticated and tradein.user_id == request.user.pk
    if not (owner or code in request.session.get(SESSION_KEY, [])):
        raise Http404
    return render(request, "tradein/booked.html", {"tradein": tradein,
                                                    "crumbs": [("Trang chủ", "/"), ("Thu cũ đổi mới", "/thu-cu-doi-moi/"), (code, None)]})
