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
        self.assertEqual({p.code for p in r.context["products"]}, {"LNLG516", "MSIKT15"})

    def test_quick_filters_select_many_and_keep_other_filters(self):
        r = self.client.get("/laptop/", {"hang": ["asus", "dell"], "gia": "15-25", "page": "1"})
        self.assertEqual({p.brand.slug for p in r.context["products"]}, {"asus", "dell"})
        brands = {o["item"].slug: o for o in r.context["quick_brands"]}
        self.assertEqual({k for k, o in brands.items() if o["checked"]}, {"asus", "dell"})
        self.assertEqual(brands["lenovo"]["url"], "?hang=asus&hang=dell&hang=lenovo&gia=15-25")
        self.assertEqual(brands["asus"]["url"], "?hang=dell&gia=15-25")
        self.assertFalse(r.context["any_tag"])

    def test_quick_filters_refreshed_only_in_htmx_response(self):
        htmx = {"HX-Request": "true"}
        self.assertNotContains(self.client.get("/laptop/"), "hx-swap-oob")
        self.assertContains(self.client.get("/laptop/", headers=htmx), 'id="quick-filters" hx-swap-oob')
        self.assertNotContains(self.client.get("/tim-kiem/", {"q": "asus"}, headers=htmx), "quick-filters")

    def test_search(self):
        r = self.client.get("/tim-kiem/", {"q": "iphone 16"})
        self.assertTrue(r.context["total"] >= 2)
        self.assertTrue(all("iPhone" in p.name for p in r.context["products"]))

    def test_price_desc_puts_products_without_price_last(self):
        p = Product.objects.get(code="IP16PM")
        p.options.update(is_active=False)
        r = self.client.get("/dien-thoai/", {"sap-xep": "gia-giam"})
        self.assertEqual(list(r.context["products"])[-1], p)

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


class SeedContentTests(TestCase):
    def test_seed_fills_seo_description_and_full_specs(self):
        from django.core.management import call_command

        from apps.catalog.models import Brand, Category, Product

        call_command("seed_demo", "--no-images", verbosity=0)
        for p in Product.objects.select_related("category"):
            self.assertTrue(p.meta_description, p.code)
            self.assertLessEqual(len(p.meta_description), 160, p.code)
            self.assertTrue(p.description, p.code)
            tmpl = {(g["group"], f["name"]) for g in p.category.spec_template for f in g["fields"]}
            have = {(s.group, s.name) for s in p.specs.all()}
            for o in p.options.all():
                have |= {tuple(k.split("|", 1)) for k in o.specs}
            self.assertEqual(tmpl - have, set(), p.code)
        self.assertFalse(Category.objects.filter(description="").exists())
        self.assertFalse(Brand.objects.filter(description="").exists())
        # Chạy lại không ghi đè nội dung đã sửa
        Product.objects.filter(code="IP16").update(meta_description="Đã sửa tay")
        call_command("seed_demo", "--no-images", verbosity=0)
        self.assertEqual(Product.objects.get(code="IP16").meta_description, "Đã sửa tay")
