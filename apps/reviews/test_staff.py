from django.test import TestCase

from apps.accounts.models import User
from apps.catalog.models import Category, Brand, Product

from .models import Review


class StaffCareTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user("staff@x.vn", "matkhau123", full_name="QT", is_staff=True)
        cls.customer = User.objects.create_user("an@example.com", "matkhau123", full_name="Nguyễn Văn An", phone="0901234567")
        cat = Category.objects.create(name="Điện thoại")
        cls.product = Product.objects.create(name="iPhone Test", category=cat, brand=Brand.objects.create(name="Apple"))
        cls.review = Review.objects.create(user=cls.customer, product=cls.product, rating=3, content="Giao chậm")

    def setUp(self):
        self.client.force_login(self.staff)

    def test_reply_and_hide(self):
        r = self.client.get("/quan-tri/danh-gia/")
        self.assertContains(r, "Giao chậm")
        self.client.post(f"/quan-tri/danh-gia/{self.review.pk}/", {"action": "reply", "reply": "Xin lỗi anh"})
        self.review.refresh_from_db()
        self.assertEqual((self.review.reply, self.review.replied_by), ("Xin lỗi anh", self.staff))
        self.assertNotContains(self.client.get("/quan-tri/danh-gia/?tl=chua"), "Giao chậm")
        self.client.post(f"/quan-tri/danh-gia/{self.review.pk}/", {"action": "hide"})
        self.review.refresh_from_db()
        self.assertFalse(self.review.is_visible)
        self.assertContains(self.client.get("/quan-tri/danh-gia/?tl=an"), "Giao chậm")

    def test_customers_and_search(self):
        self.assertContains(self.client.get("/quan-tri/khach-hang/?q=0901"), "Nguyễn Văn An")
        self.assertContains(self.client.get(f"/quan-tri/khach-hang/{self.customer.pk}/"), "an@example.com")
        self.client.post(f"/quan-tri/khach-hang/{self.customer.pk}/thao-tac/", {"action": "lock"})
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_active)
        r = self.client.post(f"/quan-tri/khach-hang/{self.customer.pk}/thao-tac/", {"action": "pos"})
        self.assertRedirects(r, "/quan-tri/ban-tai-quay/", fetch_redirect_response=False)
        self.assertEqual(self.client.session["pos"]["customer"], {"id": self.customer.pk})
        r = self.client.get("/quan-tri/tim-kiem/?q=iPhone Test")
        self.assertContains(r, "iPhone Test")
        self.assertContains(self.client.get("/quan-tri/tim-kiem/?q=An"), "Nguyễn Văn An")
