from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import User
from apps.catalog.models import Product
from apps.orders.pricing import quote

from .models import Promotion, SavedCoupon
from .services import home_placements, product_perks


def variant(slug):
    return Product.objects.get(slug=slug).default_variant


class PromotionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.user = User.objects.create_user("an@example.com", "matkhau123", full_name="An")

    def test_flash_sale_percent_capped_and_rounded(self):
        v = variant("iphone-16")
        q = quote([(v, 1)])
        sale = next(a for a in q.adjustments if a["label"] == "Giá sốc trong 24 giờ")
        expected = min(v.price * 12 / 100, 4_100_000)
        self.assertEqual(-sale["amount"] % 1000, 0)
        self.assertAlmostEqual(float(-sale["amount"]), float(expected), delta=500)

    def test_bundle_needs_both_groups(self):
        iphone, pods = variant("iphone-16-pro-max"), variant("airpods-pro-2-usbc")
        labels = lambda q: [a["label"] for a in q.adjustments]
        self.assertNotIn("iPhone kèm AirPods giảm 500.000đ", labels(quote([(iphone, 1)])))
        self.assertIn("iPhone kèm AirPods giảm 500.000đ", labels(quote([(iphone, 1), (pods, 1)])))

    def test_coupon_min_value_and_scope(self):
        mouse = variant("logitech-mx-master-3s")
        q = quote([(mouse, 1)], coupon_code="PIXEL200")
        self.assertTrue(q.coupon_error)
        q = quote([(variant("macbook-air-13-m3"), 1)], user=self.user, coupon_code="pixel200")
        self.assertEqual(q.coupon_code, "PIXEL200")
        self.assertIn(Decimal(-200_000), [a["amount"] for a in q.adjustments])
        q = quote([(variant("iphone-16"), 1)], coupon_code="LAP500")
        self.assertIn("chưa có sản phẩm", q.coupon_error)

    def test_welcome_coupon_only_first_order(self):
        v = variant("iphone-16")
        self.assertTrue(quote([(v, 1)], coupon_code="CHAOBAN").coupon_error)  # khách vãng lai
        self.assertEqual(quote([(v, 1)], user=self.user, coupon_code="CHAOBAN").coupon_code, "CHAOBAN")

    def test_expired_or_paused_not_applied(self):
        Promotion.objects.filter(code="PIXEL200").update(is_active=False)
        q = quote([(variant("macbook-air-13-m3"), 1)], coupon_code="PIXEL200")
        self.assertIn("không tồn tại", q.coupon_error)

    def test_usage_recorded_on_order(self):
        self.client.force_login(self.user)
        v = variant("macbook-air-13-m3")
        self.client.post("/gio-hang/them/", {"variant": v.pk, "qty": 1})
        self.client.post("/gio-hang/ma-giam-gia/", {"code": "PIXEL200"})
        data = {"full_name": "An", "phone": "0901234567", "email": "an@example.com", "fulfillment": "delivery",
                "province": "TP.HCM", "street": "12 Nguyễn Trãi", "speed": "standard", "payment_method": "cod", "invoice_type": "company"}
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.post("/dat-hang/", data)
        self.assertEqual(r.status_code, 302)
        promo = Promotion.objects.get(code="PIXEL200")
        self.assertEqual(promo.used_count, 1)
        order = self.user.orders.get()
        self.assertEqual(order.coupon_code, "PIXEL200")

    def test_pages_and_placements(self):
        self.assertEqual(len(home_placements()["home_strip"]), 4)
        r = self.client.get("/khuyen-mai/")
        self.assertContains(r, "PIXEL200")
        self.assertNotContains(r, "CHAOBAN")
        self.assertContains(self.client.get("/khuyen-mai/?loai=ma"), "LAP500")
        self.assertContains(self.client.get("/khuyen-mai/pk10/"), "Sao chép")
        self.client.force_login(self.user)
        self.client.post("/khuyen-mai/pk10/luu-ma/")
        self.assertTrue(SavedCoupon.objects.filter(user=self.user, promotion__code="PK10").exists())
        perks = product_perks(Product.objects.get(slug="iphone-16"), self.user)
        self.assertEqual({p.kind for p in perks[:2]}, {"auto", "bundle"})  # ưu đãi tự áp dụng xếp trước mã
        self.assertTrue(next(p for p in perks if p.code == "PIXEL200").saved is False)
        self.assertContains(self.client.get("/"), "Giá sốc trong 24 giờ")
