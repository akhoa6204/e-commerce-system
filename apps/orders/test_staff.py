from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import User
from apps.catalog.models import OptionColor

from .models import Order
from .pricing import quote
from . import services


class StaffOrderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.staff = User.objects.create_user("staff@x.vn", "matkhau123", full_name="Thu Ngân", is_staff=True)
        cls.customer = User.objects.create_user("an@example.com", "matkhau123", full_name="An")

    def setUp(self):
        self.client.force_login(self.staff)
        self.variant = OptionColor.objects.filter(stock__gte=5).select_related("option__product").first()

    def make_order(self, qty=1):
        lines = [(self.variant, qty)]
        return services.place_order(
            lines=lines, quote=quote(lines), user=self.customer, full_name="An", phone="0901234567", email="an@example.com",
            fulfillment=Order.Fulfillment.DELIVERY, address="12 Nguyễn Trãi", payment_method="cod")

    def test_non_staff_redirected(self):
        self.client.force_login(self.customer)
        for url in ["/quan-tri/", "/quan-tri/don-hang/", "/quan-tri/ban-tai-quay/"]:
            self.assertIn(self.client.get(url).status_code, (302, 403), url)

    def test_dashboard_and_revenue_partial(self):
        self.make_order()
        self.assertContains(self.client.get("/quan-tri/"), "Doanh thu")
        r = self.client.get("/quan-tri/?ky=30", HTTP_HX_REQUEST="true")
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "<html")

    def test_list_filters_and_advance(self):
        order = self.make_order()
        r = self.client.get("/quan-tri/don-hang/", {"q": order.code})
        self.assertContains(r, order.code)
        self.client.post(f"/quan-tri/don-hang/{order.code}/thao-tac/", {"action": "advance"})
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PROCESSING)
        self.assertContains(self.client.get(f"/quan-tri/don-hang/{order.code}/"), order.code)

    def test_cancel_restores_stock(self):
        stock = self.variant.stock
        order = self.make_order(2)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, stock - 2)
        self.client.post(f"/quan-tri/don-hang/{order.code}/thao-tac/", {"action": "cancel", "reason": "Hết hàng"})
        order.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertEqual(self.variant.stock, stock)

    def test_bulk_confirm_and_export(self):
        a, b = self.make_order(), self.make_order()
        self.client.post("/quan-tri/don-hang/hang-loat/", {"codes": [a.code, b.code], "action": "confirm"})
        self.assertEqual(Order.objects.filter(status=Order.Status.PROCESSING).count(), 2)
        r = self.client.post("/quan-tri/don-hang/hang-loat/", {"codes": [a.code], "action": "export"})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn(a.code, r.content.decode("utf-8-sig"))
        self.assertContains(self.client.get(f"/quan-tri/don-hang/in/?codes={a.code}"), "PHIẾU GIAO HÀNG")

    def test_mark_paid(self):
        order = self.make_order()
        self.client.post(f"/quan-tri/don-hang/{order.code}/thao-tac/", {"action": "mark_paid"})
        order.refresh_from_db()
        self.assertEqual(order.payment_status, "paid")

    def test_pos_checkout(self):
        self.assertContains(self.client.get("/quan-tri/ban-tai-quay/"), "Tạo đơn tại quầy")
        self.client.post("/quan-tri/ban-tai-quay/gio/", {"op": "add", "variant": self.variant.pk})
        r = self.client.post("/quan-tri/ban-tai-quay/gio/", {"op": "inc", "variant": self.variant.pk})
        self.assertContains(r, self.variant.option.product.name)
        r = self.client.post("/quan-tri/ban-tai-quay/thanh-toan/", {"method": "cash", "cash_given": "999999999", "print": "1"})
        order = Order.objects.get(channel=Order.Channel.POS)
        self.assertRedirects(r, f"/quan-tri/don-hang/in/?codes={order.code}&loai=hoa-don", fetch_redirect_response=False)
        self.assertEqual(order.status, Order.Status.DELIVERED)
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(order.items.get().quantity, 2)
        self.assertEqual(self.client.session["pos"]["cart"], {})
