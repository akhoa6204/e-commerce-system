import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import User
from apps.catalog.models import Brand, OptionColor
from apps.orders.models import Order

from . import services
from .models import CheckItem, DeviceType, TradeIn, TradePrice


class StaffTradeInTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.staff = User.objects.create_user("staff@x.vn", "matkhau123", full_name="QT", is_staff=True)

    def setUp(self):
        self.client.force_login(self.staff)
        self.phone = DeviceType.objects.get(slug="dien-thoai")
        self.apple = Brand.objects.get(slug="apple")
        self.row = TradePrice.objects.get(model_name="iPhone 14 Pro Max", variant="256GB")

    def slip_data(self, **extra):
        data = {"full_name": "Lê Minh Quân", "phone": "0912345045", "channel": "counter", "device_type": self.phone.pk,
                "brand": self.apple.pk, "price_row": self.row.pk, "info-imei": "350000000000932"}
        for item in services.check_items_for(self.phone, self.apple):
            opts = list(item.options.all())
            pick = next((o for o in opts if o.label in ("Xước nhẹ", "80 – 89%")), opts[0])
            data[f"chk-{item.pk}"] = pick.pk
        data.update(extra)
        return data

    def test_pages(self):
        for url in ["/quan-tri/thu-cu/phieu/", "/quan-tri/thu-cu/phieu/them/", "/quan-tri/thu-cu/bang-gia/", "/quan-tri/thu-cu/mau-kiem-tra/",
                    f"/quan-tri/thu-cu/mau-kiem-tra/?loai={self.phone.pk}&hang={self.apple.pk}"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_recalc_and_quote(self):
        r = self.client.post("/quan-tri/thu-cu/phieu/them/", self.slip_data(action="recalc"), HTTP_HX_REQUEST="true")
        self.assertContains(r, "13.700.000đ")
        self.assertFalse(TradeIn.objects.exists())
        self.client.post("/quan-tri/thu-cu/phieu/them/", self.slip_data(action="quote"))
        slip = TradeIn.objects.get()
        self.assertEqual((slip.status, slip.grade, slip.offer_price), ("quoted", "A", 13_700_000))
        r = self.client.get(f"/quan-tri/thu-cu/phieu/{slip.code}/")
        self.assertContains(r, "13.700.000đ")
        self.assertContains(self.client.get(f"/quan-tri/thu-cu/phieu/{slip.code}/in/"), "PHIẾU BÁO GIÁ")

    def test_accept_goes_to_pos_and_checkout_links_order(self):
        new = OptionColor.objects.filter(option__product__category=self.phone.category, stock__gt=0, price__gte=20_000_000).first()
        r = self.client.post("/quan-tri/thu-cu/phieu/them/", self.slip_data(action="accept", new_variant=new.pk))
        self.assertRedirects(r, "/quan-tri/ban-tai-quay/", fetch_redirect_response=False)
        slip = TradeIn.objects.get()
        r = self.client.get("/quan-tri/ban-tai-quay/")
        self.assertContains(r, f"Thu cũ đổi mới {slip.code}")
        self.client.post("/quan-tri/ban-tai-quay/thanh-toan/", {"method": "cash"})
        order = Order.objects.get(channel="pos")
        slip.refresh_from_db()
        self.assertEqual((slip.status, slip.order), ("collected", order))
        self.assertEqual(order.total, new.price - 13_700_000 - slip.bonus)

    def test_sell_only_and_decline(self):
        self.client.post("/quan-tri/thu-cu/phieu/them/", self.slip_data(action="accept"))
        self.assertEqual(TradeIn.objects.get().status, "collected")
        self.client.post("/quan-tri/thu-cu/phieu/them/", self.slip_data(action="decline"))
        self.assertEqual(TradeIn.objects.filter(status="declined").count(), 1)

    def test_prices_and_checks_editing(self):
        self.client.post("/quan-tri/thu-cu/bang-gia/", {"row": [self.row.pk], f"a-{self.row.pk}": "15.000.000", f"b-{self.row.pk}": "14.000.000",
                                                     f"c-{self.row.pk}": "12.000.000", "new-model": "iPhone 16", "new-variant": "128GB",
                                                     "new-type": self.phone.pk, "new-brand": self.apple.pk, "new-a": "16000000", "new-b": "15000000", "new-c": "13000000"})
        self.row.refresh_from_db()
        self.assertEqual(self.row.price_a, 15_000_000)
        self.assertTrue(TradePrice.objects.filter(model_name="iPhone 16").exists())
        f = SimpleUploadedFile("g.csv", "Loại máy,Hãng,Dòng máy,Dung lượng,A,B,C\nĐiện thoại,Apple,iPhone 11,64GB,3000000,2500000,2000000\n".encode())
        self.client.post("/quan-tri/thu-cu/bang-gia/nhap/", {"file": f})
        self.assertTrue(TradePrice.objects.filter(model_name="iPhone 11").exists())
        # Mẫu kiểm tra: thêm mục riêng cho Xiaomi
        xiaomi = Brand.objects.get(slug="xiaomi")
        items = [{"id": None, "name": "Tài khoản Mi", "hint": "", "replaces": None, "options": [
            {"id": None, "label": "Đã thoát", "action": "none", "amount": 0, "grade": "A"},
            {"id": None, "label": "Chưa thoát", "action": "reject", "amount": 0, "grade": "C"}]}]
        self.client.post(f"/quan-tri/thu-cu/mau-kiem-tra/?loai={self.phone.pk}&hang={xiaomi.pk}", {"items": json.dumps(items)})
        item = CheckItem.objects.get(brand=xiaomi, name="Tài khoản Mi")
        self.assertEqual(item.options.count(), 2)
        self.client.post("/quan-tri/thu-cu/loai-may/", {"name": "Đồng hồ thông minh", "info_fields": "Dòng máy, Serial", "is_active": "on"})
        dt = DeviceType.objects.get(name="Đồng hồ thông minh")
        self.assertEqual([f["label"] for f in dt.info_fields], ["Dòng máy", "Serial"])
