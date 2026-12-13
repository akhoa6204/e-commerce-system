from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import User
from apps.catalog.models import OptionColor
from apps.core.models import StoreSettings
from apps.news.models import NewsSettings
from apps.orders.pricing import shipping_fee


class StoreSettingsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser("owner@example.com", "matkhau123", full_name="Chủ")
        cls.staff = User.objects.create_user("nv@example.com", "matkhau123", full_name="NV", is_staff=True)
        cls.customer = User.objects.create_user("an@example.com", "matkhau123", full_name="An", phone="0901234567")

    def test_tabs_render_for_staff(self):
        self.client.force_login(self.staff)
        for tab in ("thong-tin", "thanh-toan", "van-chuyen", "nhan-vien", "email"):
            r = self.client.get(f"/quan-tri/cai-dat/?muc={tab}")
            self.assertEqual(r.status_code, 200, tab)
        self.assertContains(self.client.get("/quan-tri/cai-dat/?muc=nhan-vien"), "owner@example.com")

    def test_customer_cannot_open(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get("/quan-tri/cai-dat/").status_code, 302)

    def test_owner_saves_info_and_display(self):
        self.client.force_login(self.owner)
        r = self.client.post("/quan-tri/cai-dat/?muc=thong-tin", {
            "name": "Pixel House", "hotline": "1800 1234", "email": "cskh@example.com", "address": "1 Lê Lợi",
            "opening_hours": "9:00 – 21:00", "announcement_text": "Tuần lễ Apple", "announcement_on": "on"})
        self.assertEqual(r.status_code, 302)
        s = StoreSettings.load()
        self.assertEqual(s.hotline, "1800 1234")
        self.assertFalse(NewsSettings.load().show_in_menu)
        home = self.client.get("/")
        self.assertContains(home, "Tuần lễ Apple")
        self.assertContains(home, "1800 1234")

    def test_staff_cannot_change_settings(self):
        self.client.force_login(self.staff)
        self.client.post("/quan-tri/cai-dat/?muc=thong-tin", {"name": "Đổi tên", "hotline": "1", "maintenance": "on"})
        self.assertEqual(StoreSettings.load().name, "Pixel House")

    def test_payment_needs_one_method(self):
        self.client.force_login(self.owner)
        r = self.client.post("/quan-tri/cai-dat/?muc=thanh-toan", {"cod_limit": "0"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Cần bật ít nhất một phương thức thanh toán")

    def test_shipping_fee_follows_settings(self):
        s = StoreSettings.load()
        s.standard_fee, s.express_fee, s.free_ship_threshold = 25_000, 50_000, 1_000_000
        s.save()
        self.assertEqual(shipping_fee(Decimal(900_000)), 25_000)
        self.assertEqual(shipping_fee(Decimal(1_000_000)), 0)
        self.assertEqual(shipping_fee(Decimal(900_000), speed="express"), 50_000)
        self.assertEqual(shipping_fee(Decimal(900_000), fulfillment="pickup"), 0)

    def test_maintenance_hides_store_but_not_admin(self):
        s = StoreSettings.load()
        s.maintenance = True
        s.save()
        r = self.client.get("/")
        self.assertEqual(r.status_code, 503)
        self.assertContains(r, "đang bảo trì", status_code=503)
        self.assertEqual(self.client.get("/tai-khoan/dang-nhap/").status_code, 200)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get("/").status_code, 200)


class CheckoutSettingsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.user = User.objects.create_user("an@example.com", "matkhau123", full_name="An", phone="0901234567")

    def setUp(self):
        self.client.force_login(self.user)
        self.variant = OptionColor.objects.filter(stock__gte=2, price__gte=10_000_000).first()
        self.client.post("/gio-hang/them/", {"variant": self.variant.pk, "qty": 1})

    def post(self, **extra):
        data = {"full_name": "An", "phone": "0901234567", "email": "an@example.com", "fulfillment": "delivery",
                "province": "TP.HCM", "street": "12 Nguyễn Trãi", "speed": "standard", "payment_method": "cod", **extra}
        return self.client.post("/dat-hang/", data)

    def test_cod_off_hides_option_and_rejects(self):
        s = StoreSettings.load()
        s.pay_cod = False
        s.save()
        page = self.client.get("/dat-hang/")
        self.assertNotContains(page, 'value="cod"')
        r = self.post()
        self.assertEqual(r.status_code, 200)
        self.assertFalse(self.user.orders.exists())

    def test_cod_limit(self):
        s = StoreSettings.load()
        s.cod_limit = 1_000_000
        s.save()
        r = self.post()
        self.assertContains(r, "vui lòng chọn chuyển khoản")
        self.assertFalse(self.user.orders.exists())
        self.assertEqual(self.post(payment_method="bank").status_code, 302)

    def test_company_invoice_off(self):
        s = StoreSettings.load()
        s.company_invoice = False
        s.save()
        self.assertNotContains(self.client.get("/dat-hang/"), 'value="company"')
