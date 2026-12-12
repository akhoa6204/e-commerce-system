"""Các tình huống tranh chấp: mã đơn, lượt dùng mã giảm giá, hủy/thanh toán chạy đè nhau."""
import json
from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import OptionColor
from apps.payments.sepay import _find_order_code
from apps.promotions.models import Promotion

from . import services
from .models import Order
from .pricing import quote
from .tests import SEPAY


@override_settings(SEPAY=SEPAY)
class ConcurrencyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.user = User.objects.create_user("an@example.com", "matkhau123", full_name="An", phone="0901234567")
        cls.user2 = User.objects.create_user("binh@example.com", "matkhau123", full_name="Bình", phone="0907654321")

    def setUp(self):
        self.variant = OptionColor.objects.filter(stock__gte=5, price__gte=6_000_000).select_related("option__product").first()

    def place(self, user=None, coupon="", payment="cod"):
        lines = [(self.variant, 1)]
        return services.place_order(lines=lines, quote=quote(lines, user=user, coupon_code=coupon), user=user,
                                    full_name="An", phone="0901234567", email="", payment_method=payment)

    def test_code_combines_id_and_uuid(self):
        a, b = self.place(), self.place()
        self.assertEqual(a.code, f"PH-{a.pk:06d}-{a.uuid.hex[:4].upper()}")
        self.assertNotEqual(a.code, b.code)
        self.assertNotEqual(a.uuid, b.uuid)
        self.assertEqual(Order.objects.get(pk=a.pk).code, a.code)

    def test_webhook_finds_code_without_dashes_and_trailing_text(self):
        order = self.place(payment="bank")
        for content in [f"CT {order.transfer_content} thanh toan", f"{order.transfer_content}banking", order.code.lower()]:
            self.assertEqual(_find_order_code({"content": content}), order, content)
        wrong = f"PH-{order.pk:06d}-ZZZZ"
        self.assertIsNone(_find_order_code({"content": wrong}))

    def test_coupon_usage_limit_rechecked_when_placing(self):
        promo = Promotion.objects.get(code="PIXEL200")
        promo.usage_limit, promo.used_count, promo.per_user_limit = promo.used_count + 1, promo.used_count, None
        promo.save()
        # Cả hai khách đều thấy còn 1 lượt lúc tính giá...
        q1 = quote([(self.variant, 1)], user=self.user, coupon_code="PIXEL200")
        q2 = quote([(self.variant, 1)], user=self.user2, coupon_code="PIXEL200")
        self.assertEqual((q1.coupon_code, q2.coupon_code), ("PIXEL200", "PIXEL200"))
        stock = OptionColor.objects.get(pk=self.variant.pk).stock
        services.place_order(lines=[(self.variant, 1)], quote=q1, user=self.user, full_name="An", phone="1", payment_method="cod")
        # ...nhưng chỉ đơn đầu được tạo; đơn sau bị từ chối và không trừ tồn kho.
        with self.assertRaises(services.PromotionUnavailable):
            services.place_order(lines=[(self.variant, 1)], quote=q2, user=self.user2, full_name="Bình", phone="2", payment_method="cod")
        promo.refresh_from_db()
        self.assertEqual(promo.used_count, promo.usage_limit)
        self.assertEqual(OptionColor.objects.get(pk=self.variant.pk).stock, stock - 1)

    def test_double_cancel_restores_stock_once(self):
        stock = OptionColor.objects.get(pk=self.variant.pk).stock
        order = self.place()
        stale = Order.objects.get(pk=order.pk)  # request thứ hai đọc đơn trước khi request đầu hủy
        services.change_status(order, Order.Status.CANCELLED, reason="Khách hủy")
        services.change_status(stale, Order.Status.CANCELLED, reason="Nhân viên hủy")
        self.assertEqual(OptionColor.objects.get(pk=self.variant.pk).stock, stock)

    def test_customer_cannot_cancel_after_staff_shipped(self):
        order = self.place()
        stale = Order.objects.get(pk=order.pk)
        services.change_status(order, Order.Status.SHIPPING)
        with self.assertRaises(ValueError):
            services.change_status(stale, Order.Status.CANCELLED, only_from=(Order.Status.PENDING, Order.Status.PROCESSING))
        self.assertEqual(Order.objects.get(pk=order.pk).status, Order.Status.SHIPPING)

    def test_paid_order_not_cancelled_by_expiry_job(self):
        order = self.place(payment="bank")
        Order.objects.filter(pk=order.pk).update(payment_due_at=timezone.now() - timedelta(minutes=1))
        services.mark_paid(Order.objects.get(pk=order.pk))
        self.assertEqual(services.cancel_expired_transfers(), 0)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PROCESSING)

    def test_cancelled_order_cannot_be_marked_paid(self):
        order = self.place(payment="bank")
        stale = Order.objects.get(pk=order.pk)
        services.change_status(order, Order.Status.CANCELLED, reason="Quá hạn chuyển khoản")
        with self.assertRaises(ValueError):
            services.mark_paid(stale)
        self.assertEqual(Order.objects.get(pk=order.pk).payment_status, Order.PaymentStatus.UNPAID)

    def test_late_transfer_on_cancelled_order_is_flagged(self):
        order = self.place(payment="bank")
        services.change_status(order, Order.Status.CANCELLED, reason="Quá hạn chuyển khoản")
        payload = {"id": 777, "gateway": "MBBank", "transactionDate": "2026-12-12 10:00:00", "accountNumber": "0123456789",
                   "content": order.transfer_content, "transferType": "in", "transferAmount": int(order.total), "referenceCode": "FT9"}
        r = self.client.post("/thanh-toan/sepay/webhook/", json.dumps(payload), content_type="application/json",
                             HTTP_AUTHORIZATION="Apikey secret-key")
        self.assertEqual(r.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.UNPAID)
        self.assertEqual(order.bank_transactions.get().result, "Đơn đã hủy, cần hoàn tiền thủ công")
