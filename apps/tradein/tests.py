from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase

from apps.catalog.models import Brand

from . import services
from .models import CheckItem, DeviceType, TradeIn, TradePrice


class TradeInTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.phone = DeviceType.objects.get(slug="dien-thoai")
        cls.apple = Brand.objects.get(slug="apple")
        cls.row = TradePrice.objects.get(model_name="iPhone 14 Pro Max", variant="256GB")

    def pick(self, items, choices):
        """choices = {tên mục: lựa chọn}; mục còn lại chọn lựa chọn đầu tiên."""
        sel = {}
        for item in items:
            opts = list(item.options.all())
            label = choices.get(item.name)
            sel[item.pk] = next(o.pk for o in opts if o.label == label) if label else opts[0].pk
        return sel

    def test_brand_items_replace_common(self):
        names = [i.name for i in services.check_items_for(self.phone, self.apple)]
        self.assertIn("Tài khoản iCloud, Tìm iPhone", names)
        self.assertNotIn("Tài khoản", names)
        self.assertIn("Pin (xem trong Cài đặt)", names)
        self.assertNotIn("Pin", names)
        samsung = [i.name for i in services.check_items_for(self.phone, Brand.objects.get(slug="samsung"))]
        self.assertIn("Bút S Pen", samsung)
        self.assertEqual(len(names), CheckItem.objects.filter(device_type=self.phone, brand__isnull=True).count())

    def test_valuation_matches_design_example(self):
        items = services.check_items_for(self.phone, self.apple)
        v = services.evaluate(self.row, items, self.pick(items, {"Màn hình": "Xước nhẹ", "Pin (xem trong Cài đặt)": "80 – 89%"}))
        self.assertTrue(v.complete)
        self.assertEqual((v.grade, v.base_price, v.offer_price), ("A", Decimal(14_500_000), Decimal(13_700_000)))

    def test_grade_drops_and_reject(self):
        items = services.check_items_for(self.phone, self.apple)
        v = services.evaluate(self.row, items, self.pick(items, {"Vỏ, viền": "Cấn nhẹ"}))
        self.assertEqual((v.grade, v.offer_price), ("B", Decimal(13_200_000 - 400_000)))
        v = services.evaluate(self.row, items, self.pick(items, {"Tài khoản iCloud, Tìm iPhone": "Chưa thoát"}))
        self.assertTrue(v.rejected)
        self.assertEqual(v.offer_price, 0)

    def test_bonus_by_new_price(self):
        cat = self.phone.category
        self.assertEqual(services.bonus_for(cat, 30_190_000).amount, 2_000_000)
        self.assertEqual(services.bonus_for(cat, 15_000_000).amount, 1_000_000)

    def test_estimate_page_and_booking(self):
        r = self.client.get(f"/thu-cu-doi-moi/?loai=dien-thoai&hang=apple&may={self.row.pk}")
        self.assertContains(r, "iPhone 14 Pro Max · 256GB")
        self.assertContains(r, "Tình trạng máy")
        items = services.check_items_for(self.phone, self.apple)
        data = {"loai": "dien-thoai", "hang": "apple", "may": self.row.pk,
                **{f"c{k}": v for k, v in self.pick(items, {"Màn hình": "Xước nhẹ"}).items()}}
        r = self.client.post("/thu-cu-doi-moi/", data, HTTP_HX_REQUEST="true")
        self.assertContains(r, "14.200.000đ")
        from apps.tradein.forms import date_choices

        booking = {**data, "full_name": "Lê Minh Quân", "phone": "0912345045", "store": r.context["form"].fields["store"].choices[0][0],
                   "date": date_choices()[1][0], "slot": "10:00"}
        r = self.client.post("/thu-cu-doi-moi/dat-lich/", booking)
        t = TradeIn.objects.get()
        self.assertRedirects(r, f"/thu-cu-doi-moi/lich-hen/{t.code}/")
        self.assertEqual((t.status, t.channel, t.offer_price, t.bonus), ("pending", "online", 14_200_000, 2_000_000))
        self.assertTrue(t.code.startswith("TC-"))
        # Người khác không xem được lịch hẹn
        self.client.logout()
        self.client.cookies.clear()
        self.assertEqual(self.client.get(f"/thu-cu-doi-moi/lich-hen/{t.code}/").status_code, 404)

    def test_booking_validation(self):
        r = self.client.post("/thu-cu-doi-moi/dat-lich/", {"loai": "dien-thoai", "may": self.row.pk, "full_name": "", "phone": "12"})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(TradeIn.objects.exists())
