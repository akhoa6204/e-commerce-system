from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.models import OptionColor, Product
from apps.orders.pricing import quote
from apps.recommendations.models import ProductEvent
from apps.recommendations.services import bought_together
from apps.recommendations.tracking import record

from . import services
from .models import CartItem


def _context(request):
    cart = services.get_cart(request)
    items = services.cart_items(cart)
    summary = services.summarize(items)
    q = quote([(i.variant, i.quantity) for i in summary["rows"]], user=request.user if request.user.is_authenticated else None,
              coupon_code=request.session.get("coupon", ""))
    return {
        "items": items,
        "available": [i for i in items if i.available],
        "unavailable": [i for i in items if not i.available],
        "summary": summary,
        "quote": q,
        "all_selected": all(i.selected for i in items if i.available),
        **_promo_context(request, q),
    }


def _promo_context(request, q):
    """Mã đã lưu và gợi ý khuyến mãi ở giỏ hàng (nếu cài app promotions)."""
    try:
        from apps.promotions.services import cart_hint, saved_coupons
    except ImportError:
        return {}
    user = request.user if request.user.is_authenticated else None
    return {"saved_coupons": saved_coupons(user) if user else [], "cart_hint": cart_hint(q, user)}


def _render(request):
    ctx = _context(request)
    if request.headers.get("HX-Request"):
        response = render(request, "cart/partials/cart_body.html", ctx)
        response["HX-Trigger"] = '{"cart-updated": %d}' % services.count(request)
        return response
    return redirect("cart:detail")


def detail(request):
    ctx = _context(request)
    product_ids = {i.variant.option.product_id for i in ctx["items"]}
    ctx["suggestions"] = bought_together(product_ids, user=request.user)
    template = "cart/detail.html" if ctx["items"] else "cart/empty.html"
    if not ctx["items"]:
        ctx["suggestions"] = Product.objects.visible().for_cards().order_by("-sold_count")[:4]
    return render(request, template, ctx)


@require_POST
def add(request):
    variant = get_object_or_404(OptionColor.objects.select_related("option__product"), pk=request.POST.get("variant"), is_active=True)
    try:
        qty = max(1, int(request.POST.get("qty", 1)))
    except ValueError:
        qty = 1
    if variant.stock <= 0 and not variant.option.product.allow_preorder:
        messages.error(request, "Sản phẩm đã tạm hết hàng.")
        return redirect(request.META.get("HTTP_REFERER") or variant.get_absolute_url())
    services.add(request, variant, qty)
    record(request, variant.option.product, ProductEvent.Kind.CART)
    if request.POST.get("buy_now"):
        cart = services.get_cart(request)
        cart.items.exclude(variant=variant).update(selected=False)
        return redirect("orders:checkout")
    messages.success(request, f"Đã thêm {variant.title} ({variant.color}) vào giỏ hàng.")
    return redirect(request.META.get("HTTP_REFERER") or "cart:detail")


def _own_item(request, pk):
    cart = services.get_cart(request)
    return get_object_or_404(CartItem, pk=pk, cart=cart)


@require_POST
def update(request, pk):
    item = _own_item(request, pk)
    action = request.POST.get("action")
    if action == "inc":
        services.set_quantity(item, item.quantity + 1)
    elif action == "dec":
        services.set_quantity(item, item.quantity - 1)
    elif request.POST.get("qty"):
        try:
            services.set_quantity(item, int(request.POST["qty"]))
        except ValueError:
            pass
    return _render(request)


@require_POST
def toggle(request, pk):
    item = _own_item(request, pk)
    item.selected = not item.selected
    item.save(update_fields=["selected"])
    return _render(request)


@require_POST
def toggle_all(request):
    cart = services.get_cart(request)
    if cart:
        items = cart.items.all()
        select = not all(i.selected for i in items)
        items.update(selected=select)
    return _render(request)


@require_POST
def remove(request, pk):
    _own_item(request, pk).delete()
    return _render(request)


@require_POST
def apply_coupon(request):
    code = (request.POST.get("code") or "").strip().upper()
    if request.POST.get("remove") or not code:
        request.session.pop("coupon", None)
    else:
        request.session["coupon"] = code
        ctx = _context(request)
        if ctx["quote"].coupon_error:
            messages.error(request, ctx["quote"].coupon_error)
            request.session.pop("coupon", None)
        else:
            messages.success(request, f"Đã áp dụng mã {code}.")
    return redirect(request.POST.get("next") or "cart:detail")
