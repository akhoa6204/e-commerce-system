"""Thao tác giỏ hàng dùng chung cho view và các app khác (checkout, bán tại quầy)."""
from decimal import Decimal

from django.db import transaction

from .models import Cart, CartItem

MAX_QTY = 10


def get_cart(request, create=False):
    """Lấy giỏ của người dùng (hoặc của session nếu chưa đăng nhập)."""
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
        if not cart and create:
            cart = Cart.objects.create(user=request.user)
        return cart
    key = request.session.session_key
    if not key:
        if not create:
            return None
        request.session.save()
        key = request.session.session_key
    cart = Cart.objects.filter(session_key=key, user__isnull=True).first()
    if not cart and create:
        cart = Cart.objects.create(session_key=key)
    return cart


def cart_items(cart):
    if not cart:
        return []
    return list(cart.items.select_related("variant__option__product__category").prefetch_related(
        "variant__images", "variant__option__product__images"))


def add(request, variant, qty=1):
    cart = get_cart(request, create=True)
    item, created = CartItem.objects.get_or_create(cart=cart, variant=variant, defaults={"quantity": 0})
    limit = variant.stock if variant.stock > 0 else (MAX_QTY if variant.option.product.allow_preorder else 0)
    item.quantity = max(1, min(item.quantity + qty, limit or 1, MAX_QTY))
    item.selected = True
    item.save()
    return item


def set_quantity(item, qty):
    limit = item.variant.stock if item.variant.stock > 0 else MAX_QTY
    item.quantity = max(1, min(qty, limit, MAX_QTY))
    item.save(update_fields=["quantity"])
    return item


def count(request):
    cart = get_cart(request)
    if not cart:
        return 0
    return sum(cart.items.values_list("quantity", flat=True))


def summarize(items, only_selected=True):
    rows = [i for i in items if i.available and (i.selected or not only_selected)]
    subtotal = sum((i.line_total for i in rows), Decimal(0))
    saved = sum(((i.variant.compare_price or i.variant.price) - i.variant.price) * i.quantity for i in rows if i.variant.compare_price)
    return {"rows": rows, "count": sum(i.quantity for i in rows), "subtotal": subtotal, "saved": saved}


@transaction.atomic
def merge_session_cart(session_key, user):
    """Khi khách đăng nhập: gộp giỏ của session vào giỏ của tài khoản."""
    guest = Cart.objects.select_for_update().filter(session_key=session_key, user__isnull=True).first()
    if not guest:
        return
    cart, _ = Cart.objects.get_or_create(user=user)
    for item in guest.items.all():
        existing = cart.items.filter(variant=item.variant).first()
        if existing:
            existing.quantity = min(existing.quantity + item.quantity, MAX_QTY)
            existing.save(update_fields=["quantity"])
        else:
            item.cart = cart
            item.save(update_fields=["cart"])
    guest.delete()


def clear_items(cart, variant_ids):
    if cart:
        cart.items.filter(variant_id__in=variant_ids).delete()
