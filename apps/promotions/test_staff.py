from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import User
from apps.catalog.models import Category

from .models import Promotion


class StaffPromotionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.staff = User.objects.create_user("staff@x.vn", "matkhau123", full_name="QT", is_staff=True)

    def setUp(self):
        self.client.force_login(self.staff)

    def test_list_and_edit_render(self):
        p = Promotion.objects.first()
        for url in ["/quan-tri/khuyen-mai/", "/quan-tri/khuyen-mai/?status=running&loai=coupon&vi-tri=cart",
                    "/quan-tri/khuyen-mai/them/", f"/quan-tri/khuyen-mai/{p.pk}/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        r = self.client.post(f"/quan-tri/khuyen-mai/{p.pk}/xem-truoc/", {"title": "Xem trước", "bg_color": "#111111", "banner_mode": "text"})
        self.assertContains(r, "Xem trước")

    def test_create_coupon_with_scope_and_placements(self):
        laptop = Category.objects.get(slug="laptop")
        data = {"name": "Mã test", "kind": "coupon", "discount_type": "amount", "discount_value": "150000", "code": "test 150",
                "categories": [laptop.pk], "min_order_value": "0", "audience": "all", "stackable": "on",
                "banner_mode": "text", "title": "Giảm 150K", "cta_label": "Xem", "image_position": "right", "bg_color": "#1F6F5C",
                "slot-promo_page": "on", "prio-promo_page": "2", "slot-category": "on", "cats-category": [laptop.pk]}
        r = self.client.post("/quan-tri/khuyen-mai/them/", data)
        p = Promotion.objects.get(code="TEST150")
        self.assertRedirects(r, f"/quan-tri/khuyen-mai/{p.pk}/")
        self.assertEqual(list(p.categories.all()), [laptop])
        self.assertEqual(sorted(p.placements.values_list("slot", "priority")), [("category", 1), ("promo_page", 2)])
        # Bỏ vị trí Trang Khuyến mãi
        data.pop("slot-promo_page")
        self.client.post(f"/quan-tri/khuyen-mai/{p.pk}/", data)
        self.assertEqual(list(p.placements.values_list("slot", flat=True)), ["category"])
        self.client.post(f"/quan-tri/khuyen-mai/{p.pk}/tam-dung/")
        p.refresh_from_db()
        self.assertFalse(p.is_active)
        self.client.post(f"/quan-tri/khuyen-mai/{p.pk}/xoa/")
        self.assertFalse(Promotion.objects.filter(pk=p.pk).exists())

    def test_validation(self):
        r = self.client.post("/quan-tri/khuyen-mai/them/", {"name": "Sai", "kind": "coupon", "discount_type": "percent", "discount_value": "150",
                                                           "min_order_value": "0", "audience": "all", "banner_mode": "text", "title": "x",
                                                           "image_position": "right", "bg_color": "#ffffff"})
        self.assertContains(r, "Mã giảm giá cần có mã")
        self.assertContains(r, "tối đa 100%")
