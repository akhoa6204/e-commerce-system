"""
Tích hợp SePay (https://sepay.vn): khách quét VietQR để chuyển khoản, SePay gọi webhook khi tiền về.

Cấu hình trong .env: SEPAY_BANK_CODE, SEPAY_ACCOUNT_NUMBER, SEPAY_ACCOUNT_NAME, SEPAY_WEBHOOK_API_KEY.
Trên trang SePay: tạo webhook trỏ về https://<tên-miền>/thanh-toan/sepay/webhook/, kiểu xác thực "API Key".
"""
import hmac
import re
from datetime import datetime
from decimal import Decimal
from urllib.parse import urlencode

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import BankTransaction


def bank_info():
    cfg = settings.SEPAY
    return {"bank": cfg["BANK_CODE"], "account": cfg["ACCOUNT_NUMBER"], "name": cfg["ACCOUNT_NAME"],
            "configured": bool(cfg["ACCOUNT_NUMBER"])}


def qr_url(order):
    """Ảnh VietQR do SePay sinh, đã điền sẵn số tiền và nội dung chuyển khoản."""
    cfg = settings.SEPAY
    params = {"acc": cfg["ACCOUNT_NUMBER"], "bank": cfg["BANK_CODE"], "amount": int(order.total),
              "des": order.transfer_content, "template": "compact"}
    return "https://qr.sepay.vn/img?" + urlencode(params)


def verify_request(request):
    """Header Authorization: "Apikey <khoá>" (định dạng SePay gửi khi chọn xác thực API Key)."""
    key = settings.SEPAY["WEBHOOK_API_KEY"]
    if not key:
        return settings.DEBUG  # chưa cấu hình khoá: chỉ cho phép khi chạy dev
    header = request.headers.get("Authorization", "")
    token = header.split(" ", 1)[1].strip() if " " in header else header.strip()
    return hmac.compare_digest(token, key)


def _find_order_code(payload):
    from apps.orders.models import Order

    prefix = settings.SEPAY["ORDER_PREFIX"]
    candidates = [payload.get("code") or "", payload.get("content") or "", payload.get("description") or ""]
    # PH-000123-7F3A; ngân hàng thường bỏ dấu gạch và dính chữ phía sau: PH0001237F3Athanhtoan.
    # Không biết id dài bao nhiêu chữ số nên thử từng cách tách, khớp cả id lẫn mã đầy đủ mới nhận.
    pattern = re.compile(rf"{re.escape(prefix)}-?(\d{{6,}})-?([0-9A-Z]*)", re.I)
    for text in candidates:
        for m in pattern.finditer(text.replace(" ", "")):
            digits, tail = m.group(1), m.group(2).upper()
            for k in range(6, len(digits) + 1):
                suffix = (digits[k:] + tail)[:4]
                if len(suffix) < 4:
                    break
                order = Order.objects.filter(pk=int(digits[:k]), code__iexact=f"{prefix}-{digits[:k]}-{suffix}").first()
                if order:
                    return order
    return None


def _parse_date(value):
    try:
        return timezone.make_aware(datetime.strptime(value, "%Y-%m-%d %H:%M:%S"))
    except (TypeError, ValueError):
        return None


def handle_webhook(payload: dict) -> str:
    """Ghi nhận giao dịch, khớp với đơn theo nội dung chuyển khoản và đánh dấu đã thanh toán khi đủ tiền."""
    from apps.orders.models import Order
    from apps.orders.services import lock_order, mark_paid

    sepay_id = payload.get("id")
    if sepay_id is None:
        return "Thiếu id"
    try:
        with transaction.atomic():
            tx = BankTransaction.objects.create(
                sepay_id=int(sepay_id), gateway=payload.get("gateway") or "",
                account_number=payload.get("accountNumber") or "", transfer_type=payload.get("transferType") or "in",
                amount=Decimal(str(payload.get("transferAmount") or 0)), content=payload.get("content") or "",
                code=payload.get("code") or "", reference_code=payload.get("referenceCode") or "",
                transaction_date=_parse_date(payload.get("transactionDate")), raw=payload)
    except IntegrityError:
        return "Giao dịch đã xử lý trước đó"

    with transaction.atomic():
        if tx.transfer_type != "in":
            result = "Bỏ qua giao dịch tiền ra"
        else:
            order = _find_order_code(payload)
            tx.order = order
            if order:
                # Khóa đơn để webhook không chạy đè với lệnh hủy đơn quá hạn hay nhân viên thao tác cùng lúc.
                lock_order(order)
            if not order:
                result = "Không tìm thấy đơn hàng khớp nội dung"
            elif order.payment_status == Order.PaymentStatus.PAID:
                result = "Đơn đã thanh toán trước đó"
            else:
                paid = sum(order.bank_transactions.filter(transfer_type="in").values_list("amount", flat=True)) + tx.amount
                if paid >= order.total:
                    if order.status == Order.Status.CANCELLED:
                        result = "Đơn đã hủy, cần hoàn tiền thủ công"
                    else:
                        mark_paid(order, note=f"Nhận chuyển khoản {int(tx.amount):,}đ qua {tx.gateway} ({tx.reference_code})".replace(",", "."))
                        result = "Đã xác nhận thanh toán"
                else:
                    result = f"Chuyển thiếu: đã nhận {int(paid):,}đ / {int(order.total):,}đ".replace(",", ".")
        tx.result = result
        tx.save(update_fields=["order", "result"])
    return result
