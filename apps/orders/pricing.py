"""Tính tiền đơn hàng. Ưu đãi (mã giảm giá, chương trình khuyến mãi) do app promotions cung cấp nếu đã cài."""
from dataclasses import dataclass, field
from decimal import Decimal

from django.conf import settings

EXPRESS_FEE = Decimal(30_000)
STANDARD_FEE = Decimal(30_000)


@dataclass
class Quote:
    lines: list  # [(variant, qty)]
    subtotal: Decimal = Decimal(0)
    adjustments: list = field(default_factory=list)  # [{"label", "amount"(âm), "kind", "ref"}]
    shipping_fee: Decimal = Decimal(0)
    coupon_code: str = ""
    coupon_error: str = ""

    @property
    def discount_total(self):
        return -sum((a["amount"] for a in self.adjustments), Decimal(0))

    @property
    def total(self):
        return max(Decimal(0), self.subtotal - self.discount_total + self.shipping_fee)

    @property
    def saved(self):
        base = sum(((v.compare_price or v.price) - v.price) * q for v, q in self.lines if v.compare_price)
        return base + self.discount_total


def shipping_fee(subtotal, fulfillment="delivery", speed="standard"):
    if fulfillment == "pickup":
        return Decimal(0)
    if speed == "express":
        return EXPRESS_FEE
    return Decimal(0) if subtotal >= settings.STORE["free_ship_threshold"] else STANDARD_FEE


def quote(lines, user=None, coupon_code="", fulfillment="delivery", speed="standard"):
    q = Quote(lines=lines)
    q.subtotal = sum((v.price * qty for v, qty in lines), Decimal(0))
    try:
        from apps.promotions.services import apply_promotions
    except ImportError:
        apply_promotions = None
    if apply_promotions:
        apply_promotions(q, user=user, coupon_code=(coupon_code or "").strip().upper())
    elif coupon_code:
        q.coupon_error = "Mã giảm giá không hợp lệ."
    q.shipping_fee = shipping_fee(q.subtotal, fulfillment, speed)
    return q
