"""Định giá máy cũ: mục kiểm tra theo loại máy và hãng, xếp loại tự động, giá thu và trợ giá đổi mới."""
from dataclasses import dataclass, field
from decimal import Decimal

from django.db import connection, transaction
from django.utils import timezone

from .models import CheckItem, TradeBonus, TradeIn

GRADE_ORDER = "ABC"


def check_items_for(device_type, brand=None):
    """Mục chung của loại máy (trừ mục bị hãng thay thế) + mục riêng của hãng."""
    items = list(CheckItem.objects.filter(device_type=device_type, brand__isnull=True).prefetch_related("options"))
    if brand:
        own = list(CheckItem.objects.filter(device_type=device_type, brand=brand).prefetch_related("options"))
        replaced = {i.replaces_id for i in own if i.replaces_id}
        items = [i for i in items if i.pk not in replaced] + own
    return sorted(items, key=lambda i: (i.order, i.pk))


@dataclass
class Valuation:
    grade: str = "A"
    base_price: Decimal = Decimal(0)
    deductions: Decimal = Decimal(0)
    offer_price: Decimal = Decimal(0)
    rejected: bool = False
    complete: bool = False
    results: list = field(default_factory=list)

    @property
    def reject_reasons(self):
        return [f'{r["item"]}: {r["option"]}' for r in self.results if r["reject"]]


def evaluate(price_row, items, selections):
    """selections = {item_id: option_id}. Loại máy là loại thấp nhất trong các lựa chọn."""
    v = Valuation()
    worst = 0
    for item in items:
        opt = next((o for o in item.options.all() if o.pk == selections.get(item.pk)), None)
        if not opt:
            continue
        amount = opt.amount if opt.action == opt.Action.DEDUCT else Decimal(0)
        reject = opt.action == opt.Action.REJECT
        worst = max(worst, GRADE_ORDER.index(opt.grade))
        v.results.append({"item": item.name, "option": opt.label, "amount": int(amount), "grade": opt.grade, "reject": reject})
        v.deductions += amount
        v.rejected = v.rejected or reject
    v.complete = len(v.results) == len(items)
    v.grade = GRADE_ORDER[worst]
    if price_row:
        v.base_price = price_row.price_for(v.grade)
        v.offer_price = Decimal(0) if v.rejected else max(v.base_price - v.deductions, Decimal(0))
    return v


def bonus_for(category, new_price=None):
    """Trợ giá cao nhất áp dụng cho máy mới thuộc danh mục (và mức giá nếu biết)."""
    qs = TradeBonus.objects.filter(category=category)
    if new_price is not None:
        qs = qs.filter(min_price__lte=new_price)
    return qs.order_by("-amount").first()


def generate_code(now=None):
    """Mã phiếu tiếp theo trong ngày. Gọi trong transaction: khóa giữ tới khi phiếu được lưu xong,
    nên hai phiếu tạo cùng lúc không nhận trùng số."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext('tradein.generate_code'))")
    now = timezone.localtime(now)
    prefix = f"TC-{now:%d%m}-"
    last = TradeIn.objects.filter(code__startswith=prefix).order_by("-code").values_list("code", flat=True).first()
    n = int(last.rsplit("-", 1)[1]) + 1 if last else 1
    return f"{prefix}{n:03d}"


@transaction.atomic
def create_tradein(*, device_type, brand, price_row, valuation, **fields):
    bonus = bonus_for(device_type.category) if device_type.category_id else None
    return TradeIn.objects.create(
        code=generate_code(), device_type=device_type, brand=brand, price_row=price_row,
        model_name=price_row.model_name if price_row else fields.pop("model_name", ""),
        variant=price_row.variant if price_row else fields.pop("variant", ""),
        results=valuation.results, grade=valuation.grade, base_price=valuation.base_price,
        deductions=valuation.deductions, offer_price=valuation.offer_price,
        bonus=bonus.amount if bonus else 0, bonus_label=bonus.label if bonus else "", **fields)
