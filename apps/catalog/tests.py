from django.core.management import call_command
from django.test import TestCase

from .models import Product, ProductSlugRedirect


class StorefrontTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)

    def test_home_and_category_render(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        r = self.client.get("/laptop/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["total"], Product.objects.filter(category__slug="laptop").count())

    def test_filters(self):
        r = self.client.get("/laptop/", {"hang": "asus"})
        self.assertTrue(all(p.brand.slug == "asus" for p in r.context["products"]))
        r = self.client.get("/dien-thoai/", {"gia": "duoi-15"})
        self.assertTrue(all(p.min_price < 15_000_000 for p in r.context["products"]))
        r = self.client.get("/laptop/", {"nhu-cau": "gaming"})
        self.assertEqual({p.code for p in r.context["products"]}, {"LNLOQ15", "MSIKT15"})

    def test_search(self):
        r = self.client.get("/tim-kiem/", {"q": "iphone 16"})
        self.assertTrue(r.context["total"] >= 2)
        self.assertTrue(all("iPhone" in p.name for p in r.context["products"]))

    def test_product_detail_variant_and_redirect(self):
        p = Product.objects.get(code="IP16PM")
        r = self.client.get(p.get_absolute_url(), {"phien-ban": "512gb", "mau": "titan-den"})
        self.assertEqual(r.context["current"].option.slug, "512gb")
        self.assertEqual(r.context["current"].color, "Titan Đen")
        ProductSlugRedirect.objects.create(product=p, slug="iphone-16-pro-max-cu")
        r = self.client.get("/dien-thoai/iphone-16-pro-max-cu/")
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r["Location"], p.get_absolute_url())

    def test_one_default_variant(self):
        p = Product.objects.get(code="IP16PM")
        self.assertEqual(p.default_variant.sku.startswith("IP16PM-256GB"), True)
