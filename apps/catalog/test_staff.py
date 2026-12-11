import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import User

from .models import Brand, Category, OptionColor, Product, ProductSlugRedirect


class StaffCatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", "--no-promotions", verbosity=0)
        cls.staff = User.objects.create_user("staff@x.vn", "matkhau123", full_name="QT", is_staff=True)

    def setUp(self):
        self.client.force_login(self.staff)
        self.cat = Category.objects.get(slug="dien-thoai")
        self.brand = Brand.objects.first()

    def payload(self, **extra):
        variants = [{"id": None, "name": "128GB", "colors": [
            {"id": None, "color": "Đen", "hex": "#111111", "price": "10.000.000", "compare": "12000000", "stock": 5, "sku": "", "is_default": False},
            {"id": None, "color": "Trắng", "hex": "#ffffff", "price": "10000000", "compare": "", "stock": 2, "sku": "TEST-W", "is_default": True}]}]
        data = {"name": "Điện thoại Test", "category": self.cat.pk, "brand": self.brand.pk, "code": "TST", "warranty": "12 tháng",
                "description": "<p>Hay</p><script>alert(1)</script>", "is_active": "on", "labels": ["new"],
                "variants": json.dumps(variants), "image_order": ""}
        data.update(extra)
        return data

    def test_pages_render(self):
        p = Product.objects.first()
        for url in ["/quan-tri/san-pham/", "/quan-tri/san-pham/?ton=sap-het&sap-xep=gia", "/quan-tri/san-pham/them/",
                    f"/quan-tri/san-pham/{p.pk}/", "/quan-tri/san-pham/nhap/", "/quan-tri/danh-muc/them/", "/quan-tri/hang/?them=1"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertRedirects(self.client.get("/quan-tri/danh-muc/"), f"/quan-tri/danh-muc/{Category.objects.order_by('order', 'name').first().pk}/")
        r = self.client.get(f"/quan-tri/san-pham/thong-so/?category={self.cat.pk}")
        self.assertContains(r, "Thông số kỹ thuật")

    def test_create_and_edit_product(self):
        spec_key = None
        group = self.cat.spec_template[0]
        spec_key = f"spec::{group['group']}::{group['fields'][0]['name']}"
        r = self.client.post("/quan-tri/san-pham/them/", self.payload(**{spec_key: "6.1 inch"}))
        p = Product.objects.get(name="Điện thoại Test")
        self.assertRedirects(r, f"/quan-tri/san-pham/{p.pk}/")
        self.assertNotIn("script", p.description)
        self.assertEqual(p.slug, "dien-thoai-test")
        variants = list(OptionColor.objects.filter(option__product=p).order_by("order"))
        self.assertEqual(len(variants), 2)
        self.assertEqual(variants[0].compare_price, 12000000)
        self.assertTrue(variants[0].sku.startswith("TST-"))
        self.assertTrue(variants[1].is_default)
        self.assertEqual(p.specs.get().value, "6.1 inch")
        # Sửa: đổi đường dẫn, xoá màu Đen, thêm phiên bản mới
        data = self.payload(slug="dien-thoai-test-moi", variants=json.dumps([
            {"id": variants[1].option_id, "name": "128GB", "colors": [{"id": variants[1].pk, "color": "Trắng", "hex": "#fff", "price": "9500000", "compare": "", "stock": 7, "sku": "TEST-W", "is_default": True}]},
            {"id": None, "name": "256GB", "colors": [{"id": None, "color": "Đen", "hex": "#111", "price": "12000000", "compare": "", "stock": 1, "sku": "", "is_default": False}]},
        ]), **{spec_key: ""})
        self.client.post(f"/quan-tri/san-pham/{p.pk}/", data)
        p.refresh_from_db()
        self.assertEqual(p.slug, "dien-thoai-test-moi")
        self.assertTrue(ProductSlugRedirect.objects.filter(slug="dien-thoai-test", product=p).exists())
        self.assertEqual(OptionColor.objects.filter(option__product=p).count(), 2)
        self.assertEqual(OptionColor.objects.get(sku="TEST-W").price, 9500000)
        self.assertFalse(p.specs.exists())

    def test_invalid_variants_rerender(self):
        r = self.client.post("/quan-tri/san-pham/them/", self.payload(variants=json.dumps([{"name": "", "colors": []}])))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Vui lòng đặt tên")
        dup = OptionColor.objects.first().sku
        bad = json.loads(self.payload()["variants"])
        bad[0]["colors"][1]["sku"] = dup
        r = self.client.post("/quan-tri/san-pham/them/", self.payload(variants=json.dumps(bad)))
        self.assertContains(r, "đã được dùng")
        self.assertFalse(Product.objects.filter(name="Điện thoại Test").exists())

    def test_bulk_hide_and_delete(self):
        p = Product.objects.first()
        self.client.post("/quan-tri/san-pham/hang-loat/", {"ids": [p.pk], "action": "hide"})
        p.refresh_from_db()
        self.assertFalse(p.is_active)
        self.client.post(f"/quan-tri/san-pham/{p.pk}/xoa/")
        self.assertFalse(Product.objects.filter(pk=p.pk).exists())

    def test_import_csv(self):
        v = OptionColor.objects.first()
        f = SimpleUploadedFile("gia.csv", f"SKU,Giá bán,Giá gốc,Tồn kho\n{v.sku},1.234.000,,9\nKHONG-CO,1,,1\n".encode("utf-8-sig"))
        r = self.client.post("/quan-tri/san-pham/nhap/", {"file": f})
        self.assertContains(r, "KHONG-CO")
        v.refresh_from_db()
        self.assertEqual((v.price, v.stock), (1234000, 9))
        self.assertContains(self.client.get("/quan-tri/san-pham/xuat/"), v.sku)

    def test_category_and_brand(self):
        tpl = [{"group": "Pin", "fields": [{"name": "Dung lượng", "filter": True}, {"name": " ", "filter": False}]}]
        r = self.client.post("/quan-tri/danh-muc/them/", {"name": "Đồng hồ", "option_label": "Kích thước", "illustration": "watch",
                                                          "is_active": "on", "spec_template": json.dumps(tpl), "tag_names": "Thể thao, Sức khoẻ"})
        c = Category.objects.get(name="Đồng hồ")
        self.assertRedirects(r, f"/quan-tri/danh-muc/{c.pk}/")
        self.assertEqual(c.slug, "dong-ho")
        self.assertEqual(c.spec_template, [{"group": "Pin", "fields": [{"name": "Dung lượng", "filter": True}]}])
        self.assertEqual(list(c.tags.values_list("name", flat=True)), ["Thể thao", "Sức khoẻ"])
        self.client.post("/quan-tri/danh-muc/sap-xep/", {"ids": f"{c.pk},{self.cat.pk}"})
        self.assertEqual(Category.objects.order_by("order").first(), c)
        self.client.post(f"/quan-tri/danh-muc/{c.pk}/xoa/")
        self.assertFalse(Category.objects.filter(pk=c.pk).exists())
        self.client.post("/quan-tri/hang/?them=1", {"name": "Garmin", "categories": [self.cat.pk], "is_active": "on"})
        b = Brand.objects.get(name="Garmin")
        self.assertEqual(b.slug, "garmin")
        self.assertFalse(b.show_on_home)
        self.assertEqual(list(b.categories.all()), [self.cat])
