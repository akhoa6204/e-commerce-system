import re

from django.core import mail
from django.test import TestCase

from .models import User


class AccountFlowTests(TestCase):
    def register(self, **extra):
        data = {"full_name": "Nguyễn Văn An", "phone": "0901234567", "email": "an@example.com",
                "password1": "matkhau123", "password2": "matkhau123", "agree": "on", "marketing_opt_in": "on", **extra}
        return self.client.post("/tai-khoan/dang-ky/", data)

    def test_register_sends_welcome_and_verify(self):
        r = self.register()
        self.assertEqual(r.status_code, 302)
        user = User.objects.get(email="an@example.com")
        self.assertTrue(user.marketing_opt_in)
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r"/tai-khoan/xac-nhan-email/[^\"]+/", mail.outbox[0].alternatives[0][0]).group(0)
        self.client.get(link)
        user.refresh_from_db()
        self.assertTrue(user.email_verified)

    def test_register_rejects_duplicate_phone(self):
        self.register()
        self.client.post("/tai-khoan/dang-xuat/")
        r = self.register(email="khac@example.com")
        self.assertEqual(r.status_code, 200)
        self.assertIn("phone", r.context["form"].errors)

    def test_login_with_phone(self):
        User.objects.create_user("an@example.com", "matkhau123", full_name="An", phone="0901234567")
        r = self.client.post("/tai-khoan/dang-nhap/", {"username": "0901234567", "password": "matkhau123"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get("/tai-khoan/thong-tin/").status_code, 200)

    def test_address_and_invoice(self):
        user = User.objects.create_user("an@example.com", "matkhau123", full_name="An")
        self.client.force_login(user)
        r = self.client.post("/tai-khoan/dia-chi/them/", {"full_name": "An", "phone": "0901234567", "province": "TP.HCM",
                                                          "district": "Q1", "ward": "Bến Thành", "street": "12 Nguyễn Trãi", "label": "home"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(user.addresses.get().is_default)
        r = self.client.post("/tai-khoan/hoa-don/them/", {"company_name": "ABC", "tax_code": "0312345678", "email": "kt@abc.vn", "address": "HCM"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(user.invoice_profiles.count(), 1)

    def test_forgot_password_otp(self):
        user = User.objects.create_user("an@example.com", "matkhau123", full_name="An")
        self.client.post("/tai-khoan/quen-mat-khau/", {"step": 1, "email": "an@example.com"})
        code = re.search(r"(\d{6}) là mã", mail.outbox[0].subject).group(1)
        r = self.client.post("/tai-khoan/quen-mat-khau/", {"step": 2, "code": "000000" if code != "000000" else "111111"})
        self.assertEqual(r.status_code, 200)
        self.client.post("/tai-khoan/quen-mat-khau/", {"step": 2, "code": code})
        r = self.client.post("/tai-khoan/quen-mat-khau/", {"step": 3, "password1": "moi12345a", "password2": "moi12345a"})
        self.assertRedirects(r, "/tai-khoan/dang-nhap/")
        user.refresh_from_db()
        self.assertTrue(user.check_password("moi12345a"))

    def test_staff_area_requires_staff(self):
        user = User.objects.create_user("an@example.com", "matkhau123", full_name="An")
        self.client.force_login(user)
        self.assertEqual(self.client.get("/quan-tri/").status_code, 403)


class AccountPagesTests(TestCase):
    def setUp(self):
        from apps.accounts.models import Address, InvoiceProfile

        self.user = User.objects.create_user("an@example.com", "matkhau123", full_name="Nguyễn Văn An")
        Address.objects.create(user=self.user, full_name="An", phone="0901234567", street="12 Nguyễn Trãi", province="TP.HCM", is_default=True)
        InvoiceProfile.objects.create(user=self.user, company_name="Công ty ABC", tax_code="0312345678", email="kt@abc.vn", address="Q1")
        self.client.force_login(self.user)

    def test_account_pages_render_with_eight_item_menu(self):
        for url, text in [("/tai-khoan/", "Đơn hàng của tôi"), ("/tai-khoan/thong-tin/", "Thông tin tài khoản"),
                          ("/tai-khoan/dia-chi/", "12 Nguyễn Trãi"), ("/tai-khoan/hoa-don/", "Công ty ABC"),
                          ("/tai-khoan/ma-giam-gia/", "Còn hạn (0)"), ("/tai-khoan/doi-mat-khau/", "Quên mật khẩu hiện tại?")]:
            r = self.client.get(url)
            self.assertContains(r, text, msg_prefix=url)
            for item in ["Sổ địa chỉ", "Thông tin hoá đơn", "Mã giảm giá đã lưu", "Đổi mật khẩu", "Đăng xuất"]:
                self.assertContains(r, item, msg_prefix=url)
        # Trang thông tin chỉ còn form cá nhân
        self.assertNotContains(self.client.get("/tai-khoan/thong-tin/"), "12 Nguyễn Trãi")

    def test_address_saved_returns_to_address_book(self):
        r = self.client.post("/tai-khoan/dia-chi/them/", {"full_name": "An", "phone": "0901234567", "street": "1 Lê Lợi",
                                                         "province": "TP.HCM", "district": "Q1", "ward": "Bến Nghé", "label": "home"})
        self.assertRedirects(r, "/tai-khoan/dia-chi/")

    def test_saved_coupons_grouped_by_state(self):
        from django.utils import timezone

        from apps.promotions.models import Promotion, SavedCoupon

        live = Promotion.objects.create(name="A", slug="a", kind="coupon", code="LIVE10", title="Giảm 10%",
                                        discount_type="percent", discount_value=10)
        old = Promotion.objects.create(name="B", slug="b", kind="coupon", code="OLD5", title="Giảm 5%",
                                       discount_type="percent", discount_value=5, ends_at=timezone.now() - timezone.timedelta(days=1))
        SavedCoupon.objects.create(user=self.user, promotion=live)
        SavedCoupon.objects.create(user=self.user, promotion=old)
        r = self.client.get("/tai-khoan/ma-giam-gia/")
        self.assertContains(r, "Còn hạn (1)")
        self.assertContains(r, "Hết hạn (1)")
        self.assertContains(r, "LIVE10")
        self.assertNotContains(r, "OLD5")
        self.assertContains(self.client.get("/tai-khoan/ma-giam-gia/?tab=het-han"), "OLD5")
