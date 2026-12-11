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
