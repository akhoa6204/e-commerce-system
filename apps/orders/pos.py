"""Bán tại quầy: tìm sản phẩm, giỏ quầy (lưu trong session), chọn khách, thanh toán và in hóa đơn."""
from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import User
from apps.catalog.models import Category, OptionColor

from . import services
from .models import Order
from .pricing import quote
from .staff_views import staff_required

SESSION = "pos"
PAY_METHODS = [("cash", "Tiền mặt"), ("bank", "Chuyển khoản"), ("card", "Quẹt thẻ")]


def _state(request):
    return request.session.setdefault(SESSION, {"cart": {}, "customer": None, "coupon": "", "held": []})


def _save(request):
    request.session.modified = True


def _lines(state):
    ids = [int(k) for k in state["cart"]]
    variants = {v.pk: v for v in OptionColor.objects.filter(pk__in=ids).select_related("option__product__category")}
    return [(variants[int(k)], q) for k, q in state["cart"].items() if int(k) in variants]


def _customer(state):
    c = state.get("customer")
    if c and c.get("id"):
        user = User.objects.filter(pk=c["id"]).annotate(n=Count("orders")).first()
        return {"id": user.pk, "name": user.full_name, "phone": user.phone, "email": user.email, "orders": user.n} if user else None
    return c


def _cart_context(request):
    state = _state(request)
    lines = _lines(state)
    customer = _customer(state)
    user = User.objects.filter(pk=customer["id"]).first() if customer and customer.get("id") else None
    q = quote(lines, user=user, coupon_code=state.get("coupon", ""), fulfillment="pickup")
    tradein = _tradein(state, lines, q)
    return {"lines": lines, "quote": q, "tradein": tradein, "customer": customer, "held": state.get("held", []), "count": sum(n for _, n in lines),
            "pay_methods": PAY_METHODS, "store_name": settings.STORE["pickup_stores"][0][1]}


def _tradein(state, lines, q):
    """Phiếu thu cũ gắn với đơn quầy: trừ giá thu (và trợ giá nếu khách mua đúng máy mới đã chọn) vào đơn."""
    code = state.get("tradein")
    if not code:
        return None
    from apps.tradein.models import TradeIn

    slip = TradeIn.objects.filter(code=code, order__isnull=True, status=TradeIn.Status.QUOTED).first()
    if not slip:
        state.pop("tradein", None)
        return None
    buys_new = any(v.pk == slip.new_variant_id for v, _ in lines)
    credit = min(slip.offer_price + (slip.bonus if buys_new else 0), q.subtotal - q.discount_total)
    if credit > 0:
        q.adjustments.append({"label": f"Thu cũ đổi mới {slip.code}", "amount": -credit, "kind": "tradein", "ref": slip.code})
    slip.credit = credit
    return slip


def _variants(q="", category="", in_stock=True):
    qs = (OptionColor.objects.filter(is_active=True, option__is_active=True, option__product__is_active=True)
          .select_related("option__product__category").order_by("-option__product__sold_count", "option__order", "order"))
    if q:
        qs = qs.filter(Q(option__product__name__icontains=q) | Q(sku__iexact=q) | Q(sku__icontains=q) | Q(option__name__icontains=q))
    if category:
        qs = qs.filter(option__product__category__slug=category)
    if in_stock:
        qs = qs.filter(stock__gt=0)
    return qs[:24]


@staff_required
def pos(request):
    ctx = _cart_context(request)
    ctx.update(categories=Category.objects.filter(is_active=True), variants=_variants())
    return render(request, "orders/staff/pos.html", ctx)


@staff_required
def product_search(request):
    variants = _variants(request.GET.get("q", "").strip(), request.GET.get("dm", ""), request.GET.get("con-hang") == "1")
    return render(request, "orders/staff/partials/pos_grid.html", {"variants": variants})


@staff_required
@require_POST
def cart_action(request):
    state = _state(request)
    op = request.POST.get("op")
    vid = request.POST.get("variant", "")
    cart = state["cart"]
    if op == "scan":
        code = request.POST.get("q", "").strip()
        v = OptionColor.objects.filter(sku__iexact=code, is_active=True).first()
        if v:
            cart[str(v.pk)] = cart.get(str(v.pk), 0) + 1
    elif op == "add" and vid:
        cart[vid] = cart.get(vid, 0) + 1
    elif op == "inc" and vid in cart:
        cart[vid] += 1
    elif op == "dec" and vid in cart:
        cart[vid] -= 1
        if cart[vid] <= 0:
            del cart[vid]
    elif op == "remove":
        cart.pop(vid, None)
    elif op == "coupon":
        state["coupon"] = request.POST.get("code", "").strip().upper()
    elif op == "customer":
        state["customer"] = {"id": int(request.POST["user"])} if request.POST.get("user", "").isdigit() else None
    elif op == "customer_new":
        name, phone = request.POST.get("name", "").strip(), request.POST.get("phone", "").strip()
        state["customer"] = {"name": name, "phone": phone} if name and phone else None
    elif op == "walkin":
        state["customer"] = None
    elif op == "hold" and cart:
        lines = _lines(state)
        label = ", ".join(v.option.product.name for v, _ in lines[:2])
        state["held"] = (state.get("held", []) + [{"cart": cart, "customer": state.get("customer"), "coupon": state.get("coupon", ""),
                                                   "label": label, "at": timezone.localtime().strftime("%H:%M")}])[-5:]
        state.update(cart={}, customer=None, coupon="")
    elif op == "resume":
        idx = int(request.POST.get("index", -1))
        held = state.get("held", [])
        if 0 <= idx < len(held):
            item = held.pop(idx)
            if state["cart"]:  # Đơn đang làm dở được lưu tạm trước khi mở đơn khác
                held.append({"cart": state["cart"], "customer": state.get("customer"), "coupon": state.get("coupon", ""),
                             "label": "Đơn đang làm", "at": timezone.localtime().strftime("%H:%M")})
            state.update(cart=item["cart"], customer=item["customer"], coupon=item["coupon"])
    elif op == "clear":
        state.update(cart={}, coupon="")
        state.pop("tradein", None)
    elif op == "tradein_clear":
        state.pop("tradein", None)
    _save(request)
    ctx = _cart_context(request)
    if op == "coupon" and ctx["quote"].coupon_error:
        ctx["coupon_error"] = ctx["quote"].coupon_error
        state["coupon"] = ""
        _save(request)
    return render(request, "orders/staff/partials/pos_cart.html", ctx)


@staff_required
def customer_lookup(request):
    phone = request.GET.get("phone", "").strip().replace(" ", "")
    users = []
    if len(phone) >= 4:
        users = list(User.objects.filter(Q(phone__icontains=phone) | Q(email__icontains=phone) | Q(full_name__icontains=phone))
                     .annotate(n=Count("orders"))[:5])
    return render(request, "orders/staff/partials/pos_customers.html", {"users": users, "phone": phone})


@staff_required
@require_POST
def checkout(request):
    state = _state(request)
    ctx = _cart_context(request)
    lines, q, customer = ctx["lines"], ctx["quote"], ctx["customer"]
    if not lines:
        messages.error(request, "Giỏ quầy đang trống.")
        return redirect("staff_orders:pos")
    method = request.POST.get("method", "cash")
    if method not in dict(PAY_METHODS):
        method = "cash"
    user = User.objects.filter(pk=customer["id"]).first() if customer and customer.get("id") else None
    need_invoice = bool(request.POST.get("need_invoice"))
    try:
        with transaction.atomic():
            order = services.place_order(
                lines=lines, quote=q, user=user, created_by=request.user, channel=Order.Channel.POS,
                full_name=(customer or {}).get("name") or "Khách lẻ", phone=(customer or {}).get("phone") or "",
                email=(customer or {}).get("email") or "", fulfillment=Order.Fulfillment.PICKUP, store=ctx["store_name"],
                payment_method=method, need_invoice=need_invoice,
                invoice_type="company" if need_invoice else "", invoice_name=request.POST.get("invoice_name", "")[:255] if need_invoice else "",
                invoice_tax_code=request.POST.get("invoice_tax_code", "")[:20] if need_invoice else "",
                invoice_email=request.POST.get("invoice_email", "")[:254] if need_invoice else "",
                note=request.POST.get("note", "")[:500])
            services.mark_paid(order, note=f"Thanh toán tại quầy: {dict(PAY_METHODS)[method]}", actor=request.user)
            services.change_status(order, Order.Status.DELIVERED, actor=request.user)
            if ctx["tradein"]:
                from apps.tradein.models import TradeIn

                slip = ctx["tradein"]
                # Khóa phiếu và kiểm tra lại: hai quầy cùng dùng một phiếu thì quầy sau bị từ chối.
                if not TradeIn.objects.select_for_update(no_key=True).filter(
                        pk=slip.pk, order__isnull=True, status=TradeIn.Status.QUOTED).exists():
                    raise services.OrderError(f"Phiếu thu cũ {slip.code} vừa được dùng cho đơn khác.")
                slip.order, slip.status, slip.collected_at = order, slip.Status.COLLECTED, timezone.now()
                slip.save(update_fields=["order", "status", "collected_at", "updated_at"])
                order.events.create(message=f"Thu máy cũ {slip.model_name} theo phiếu {slip.code}", actor=request.user, is_internal=True)
            given = request.POST.get("cash_given", "").replace(".", "").replace(",", "")
            if method == "cash" and given.isdigit() and int(given) >= order.total:
                order.events.create(message=f"Khách đưa {int(given):,}đ, tiền thừa {int(given) - int(order.total):,}đ".replace(",", "."),
                                    actor=request.user, is_internal=True)
    except services.OrderError as e:
        messages.error(request, str(e))
        return redirect("staff_orders:pos")
    state.update(cart={}, customer=None, coupon="")
    state.pop("tradein", None)
    _save(request)
    messages.success(request, f"Đã tạo đơn {order.code}.")
    if request.POST.get("print"):
        return redirect(f"/quan-tri/don-hang/in/?codes={order.code}&loai=hoa-don")
    return redirect("staff_orders:pos")
