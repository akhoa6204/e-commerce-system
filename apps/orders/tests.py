import json

from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.catalog.models import OptionColor

from .models import Order

SEPAY = {"BANK_CODE": "MBBank", "ACCOUNT_NUMBER": "0123456789", "ACCOUNT_NAME": "PIXEL HOUSE",
         "WEBHOOK_API_KEY": "secret-key", "ORDER_PREFIX": "PH", "PAYMENT_TIMEOUT_MINUTES": 30}


@override_settings(SEPAY=SEPAY)
class CheckoutFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.user = User.objects.create_user("an@example.com", "matkhau123", full_name="Nguyễn Văn An", phone="0901234567")

    def setUp(self):
        self.variant = OptionColor.objects.filter(stock__gte=5).select_related("option__product").first()

    def add_to_cart(self, qty=2):
        return self.client.post("/gio-hang/them/", {"variant": self.variant.pk, "qty": qty})

    def checkout(self, **extra):
        data = {"full_name": "Nguyễn Văn An", "phone": "0901234567", "email": "an@example.com", "fulfillment": "delivery",
                "province": "TP.HCM", "district": "Q1", "ward": "Bến Thành", "street": "12 Nguyễn Trãi", "speed": "standard",
                "payment_method": "cod", "invoice_type": "company", "save_address": "on", **extra}
        return self.client.post("/dat-hang/", data)

    def test_guest_cart_merges_on_login(self):
        self.add_to_cart(1)
        self.client.post("/tai-khoan/dang-nhap/", {"username": "an@example.com", "password": "matkhau123"})
        self.assertEqual(self.user.cart.items.get().variant, self.variant)

    def test_cod_checkout_creates_order_and_decrements_stock(self):
        self.client.force_login(self.user)
        stock = self.variant.stock
        self.add_to_cart(2)
        with self.captureOnCommitCallbacks(execute=True):
            r = self.checkout()
        order = Order.objects.get()
        self.assertRedirects(r, f"/dat-hang/{order.code}/")
        self.assertEqual(order.items.get().quantity, 2)
        self.assertEqual(order.total, self.variant.price * 2 + order.shipping_fee)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, stock - 2)
        self.assertEqual(self.user.cart.items.count(), 0)
        self.assertEqual(self.user.addresses.count(), 1)
        self.assertIn(order.code, mail.outbox[0].subject)
        # Khách hủy đơn: hoàn tồn kho
        self.client.post(f"/tai-khoan/don-hang/{order.code}/huy/", {"reason": "Tôi không còn nhu cầu mua"})
        order.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertEqual(self.variant.stock, stock)

    def test_bank_transfer_confirmed_by_sepay_webhook(self):
        self.client.force_login(self.user)
        self.add_to_cart(1)
        self.checkout(payment_method="bank")
        order = Order.objects.get()
        self.assertTrue(order.is_awaiting_transfer)
        page = self.client.get(f"/dat-hang/{order.code}/")
        self.assertContains(page, "qr.sepay.vn")
        self.assertContains(page, order.transfer_content)

        payload = {"id": 9001, "gateway": "MBBank", "transactionDate": "2026-12-12 10:00:00", "accountNumber": "0123456789",
                   "code": None, "content": f"CT {order.transfer_content} thanh toan", "transferType": "in",
                   "transferAmount": int(order.total), "accumulated": 0, "referenceCode": "FT1", "description": ""}
        r = self.client.post("/thanh-toan/sepay/webhook/", json.dumps(payload), content_type="application/json")
        self.assertEqual(r.status_code, 401)
        r = self.client.post("/thanh-toan/sepay/webhook/", json.dumps(payload), content_type="application/json",
                             HTTP_AUTHORIZATION="Apikey secret-key")
        self.assertEqual(r.json(), {"success": True})
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)
        self.assertEqual(order.status, Order.Status.PROCESSING)
        # Gửi lại cùng giao dịch: không xử lý trùng
        r = self.client.post("/thanh-toan/sepay/webhook/", json.dumps(payload), content_type="application/json",
                             HTTP_AUTHORIZATION="Apikey secret-key")
        self.assertEqual(order.bank_transactions.count(), 1)

    def test_underpaid_transfer_keeps_order_unpaid(self):
        self.client.force_login(self.user)
        self.add_to_cart(1)
        self.checkout(payment_method="bank")
        order = Order.objects.get()
        payload = {"id": 9002, "content": order.transfer_content, "transferType": "in", "transferAmount": 1000}
        self.client.post("/thanh-toan/sepay/webhook/", json.dumps(payload), content_type="application/json",
                         HTTP_AUTHORIZATION="Apikey secret-key")
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.UNPAID)

    def test_my_orders_pages(self):
        self.client.force_login(self.user)
        self.add_to_cart(1)
        self.checkout()
        order = Order.objects.get()
        self.assertContains(self.client.get("/tai-khoan/don-hang/"), order.code)
        self.assertEqual(self.client.get(f"/tai-khoan/don-hang/{order.code}/").status_code, 200)
        other = User.objects.create_user("b@example.com", "matkhau123", full_name="B")
        self.client.force_login(other)
        self.assertEqual(self.client.get(f"/tai-khoan/don-hang/{order.code}/").status_code, 404)
