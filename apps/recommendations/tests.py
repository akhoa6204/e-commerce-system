from datetime import timedelta
from unittest.mock import patch

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import OptionColor, Product
from apps.orders import services as orders
from apps.orders.models import Order
from apps.orders.pricing import quote

from . import services
from .building import build_embeddings, build_pairs
from .models import VECTOR_DIM, ProductEmbedding, ProductEvent, ProductPair, SearchTerm
from .query import parse
from .search import fuse, search
from .tracking import delete_old

BROWSER = {"HTTP_USER_AGENT": "Mozilla/5.0"}


def fake_vectors(texts, **kwargs):
    """Model giả: câu nói về chụp ảnh nằm một hướng, còn lại nằm hướng khác."""
    return [[1.0, 0.1] + [0.0] * (VECTOR_DIM - 2) if "camera" in t.lower() or "chụp ảnh" in t.lower()
            else [0.1, 1.0] + [0.0] * (VECTOR_DIM - 2) for t in texts]


class ParseTests(SimpleTestCase):
    def test_price(self):
        cases = {
            "laptop dưới 20 triệu": (None, 20_000_000), "trên 15tr": (15_000_000, None),
            "từ 10 đến 15 triệu": (10_000_000, 15_000_000), "5-10 triệu": (5_000_000, 10_000_000), "từ 20 đến 10 triệu": (10_000_000, 20_000_000),
            "tầm 10 triệu": (8_500_000, 11_500_000), "sạc dưới 500k": (None, 500_000), "dưới 7,5 triệu": (None, 7_500_000),
            "iphone 15 128gb": (None, None), "màn hình 2k": (None, None), "sạc 200k": (170_000, 230_000),
        }
        for q, expected in cases.items():
            p = parse(q)
            self.assertEqual((p.price_min, p.price_max), expected, q)

    def test_words_and_category(self):
        p = parse("Laptop mỏng nhẹ dưới 20 triệu")
        self.assertEqual((p.category, p.words, p.text), ("laptop", ["mong", "nhe"], "Laptop mỏng nhẹ"))
        self.assertEqual(parse("củ sạc cho laptop").category, "")
        self.assertEqual(parse("ip15 128 GB").words, ["iphone", "15", "128gb"])

    def test_skipped_condition_is_ignored(self):
        p = parse("laptop dưới 20 triệu", skip=["gia", "danh-muc"])
        self.assertEqual((p.category, p.price_max), ("", None))
        self.assertEqual(p.words, [])

    def test_fuse_prefers_items_in_both_lists(self):
        self.assertEqual(fuse((1, [1, 2, 3]), (1, [3, 4]))[0], 3)


class StoreCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)

    def names(self, q, **kwargs):
        result = search(Product.objects.visible().with_price(), q, **kwargs)
        names = dict(Product.objects.values_list("pk", "name"))
        return [names[pk] for pk in result.ids]


class SearchTests(StoreCase):
    def test_without_accents_and_with_typos(self):
        self.assertEqual(self.names("dien thoai"), self.names("điện thoại"))
        self.assertEqual(len(self.names("điện thoại")), 10)
        self.assertEqual(set(self.names("ihpone")), set(self.names("iphone")))
        self.assertEqual(self.names("samsumg a15")[0], "Samsung Galaxy A15")

    def test_model_name_returns_only_that_model(self):
        self.assertEqual(set(self.names("ip 15")), {"iPhone 15", "iPhone 15 Plus"})
        self.assertEqual(self.names("XRN14"), ["Xiaomi Redmi Note 14"])

    def test_price_in_query(self):
        self.assertEqual(self.names("laptop dưới 20 triệu"), ["ASUS Vivobook 15"])

    def test_need_matches_tag_without_model(self):
        names = self.names("máy pin trâu cho người lớn tuổi")
        self.assertEqual(set(names), {"Samsung Galaxy A15", "Xiaomi Redmi Note 14", "iPhone 15 Plus"})

    def test_unknown_words_return_nothing(self):
        self.assertEqual(self.names("tivi"), [])

    def test_vector_fills_in_when_keywords_do_not_match(self):
        with patch("apps.recommendations.building.embed_passages", fake_vectors):
            build_embeddings()
        with patch("apps.recommendations.search.embed_query", lambda t: fake_vectors([t])[0]):
            found = search(Product.objects.visible().with_price(), "đồ chụp ảnh đẹp")
            self.assertEqual(self.names("ip 15")[0], "iPhone 15")  # tên máy không bị vector làm loãng
        self.assertTrue(found.ids)
        self.assertTrue(all("camera" in p.description.lower() + str(list(p.specs.values_list("name", "group"))).lower()
                            for p in Product.objects.filter(pk__in=found.ids)))

    def test_search_works_when_model_fails(self):
        with patch("apps.recommendations.building.embed_passages", fake_vectors):
            build_embeddings()
        with patch("apps.recommendations.embeddings._load", side_effect=RuntimeError("no model")), self.assertLogs(level="WARNING"):
            self.assertIn("iPhone 15 Plus", self.names("máy pin trâu cho người lớn tuổi"))

    def test_page_shows_removable_conditions(self):
        r = self.client.get("/tim-kiem/", {"q": "laptop dưới 20 triệu"})
        self.assertEqual(r.context["sort"], "phu-hop")
        self.assertEqual([label for label, _ in r.context["chips"]], ["Laptop", "Dưới 20 triệu"])
        r = self.client.get("/tim-kiem/" + r.context["chips"][1][1])  # bỏ điều kiện giá
        self.assertEqual([label for label, _ in r.context["chips"]], ["Laptop"])
        self.assertEqual(r.context["total"], 6)
        self.assertContains(r, 'name="bo" value="gia"')
        r = self.client.get("/tim-kiem/" + r.context["chips"][0][1])  # bỏ nốt danh mục: xem tất cả
        self.assertEqual(r.context["total"], Product.objects.visible().count())

    def test_page_sort_and_filter_on_results(self):
        r = self.client.get("/tim-kiem/", {"q": "điện thoại", "sap-xep": "gia-tang", "hang": "apple"})
        prices = [p.min_price for p in r.context["products"]]
        self.assertEqual(prices, sorted(prices))
        self.assertEqual({p.brand.slug for p in r.context["products"]}, {"apple"})
        self.assertEqual(self.client.get("/dien-thoai/").context["sort"], "noi-bat")


class RecommendTests(StoreCase):
    def order(self, *codes, user=None):
        lines = [(OptionColor.objects.filter(option__product__code=c, stock__gt=0).select_related("option__product").first(), 1) for c in codes]
        return orders.place_order(lines=lines, quote=quote(lines, user=user), user=user, full_name="An", phone="0901234567",
                                  email="", payment_method="cod")

    def test_similar_products_same_category_and_in_stock(self):
        p = Product.objects.get(code="MSIKT15")
        gone = Product.objects.get(code="LNLG516")
        self.assertEqual(services.similar_products(p)[0], gone)  # laptop gaming cùng tầm giá
        OptionColor.objects.filter(option__product=gone).update(stock=0)
        result = services.similar_products(p)
        self.assertNotIn(gone, result)
        self.assertNotIn(p, result)
        self.assertEqual({r.category_id for r in result}, {p.category_id})

    def test_similar_products_fills_up_small_category(self):
        self.assertEqual(len(services.similar_products(Product.objects.get(code="IP14PU"))), 4)

    def test_pairs_need_three_orders_and_drive_cart_suggestions(self):
        for _ in range(2):
            self.order("IP16", "SNXM5")
        self.assertEqual(build_pairs(), 0)
        self.order("IP16", "SNXM5")
        self.order("IP15", "JBLF6")
        cancelled = self.order("IP16", "JBLF6")
        orders.change_status(cancelled, Order.Status.CANCELLED)
        self.assertEqual(build_pairs(), 1)
        self.assertEqual(ProductPair.objects.count(), 2)
        Product.objects.update(sold_count=0)
        ids = [Product.objects.get(code="IP16").pk]
        self.assertEqual(services.bought_together(ids)[0].code, "SNXM5")

    def test_recently_bought_is_not_suggested(self):
        user = User.objects.create_user("an@example.com", "matkhau123", full_name="An")
        self.order("SNXM5", user=user)
        codes = [p.code for p in services.bought_together([], limit=10, user=user)]
        self.assertNotIn("SNXM5", codes)

    def test_embeddings_only_rebuilt_when_text_changes(self):
        with patch("apps.recommendations.building.embed_passages", fake_vectors):
            self.assertEqual(build_embeddings(), Product.objects.count())
            self.assertEqual(build_embeddings(), 0)
            Product.objects.filter(code="IP16").update(subtitle="Bản mới")
            self.assertEqual(build_embeddings(), 1)
        self.assertEqual(ProductEmbedding.objects.count(), Product.objects.count())


class TrackingTests(StoreCase):
    def view(self, code, **headers):
        return self.client.get(Product.objects.get(code=code).get_absolute_url(), **{**BROWSER, **headers})

    def test_view_recorded_once_and_home_is_personalised(self):
        self.assertEqual(self.client.get("/", **BROWSER).context["for_you"], [])
        self.view("MSIKT15")
        self.view("MSIKT15")
        self.assertEqual(ProductEvent.objects.count(), 1)
        r = self.client.get("/", **BROWSER)
        self.assertContains(r, "Gợi ý cho bạn")
        self.assertEqual(r.context["for_you"][0].code, "LNLG516")

    def test_home_prefers_viewed_category_over_best_sellers(self):
        Product.objects.filter(category__slug="dien-thoai").update(sold_count=50_000)
        with patch("apps.recommendations.building.embed_passages", fake_vectors):
            build_embeddings()
        self.view("MSIKT15")
        suggested = self.client.get("/", **BROWSER).context["for_you"]
        self.assertEqual({p.category.slug for p in suggested}, {"laptop"})

    def test_bots_and_staff_are_ignored(self):
        self.view("IP16", HTTP_USER_AGENT="Googlebot/2.1")
        self.client.force_login(User.objects.create_user("nv@example.com", "matkhau123", full_name="NV", is_staff=True))
        self.view("IP16")
        self.assertEqual(ProductEvent.objects.count(), 0)

    def test_history_follows_customer_after_login(self):
        self.view("IP16")
        user = User.objects.create_user("an@example.com", "matkhau123", full_name="An")
        self.client.post("/tai-khoan/dang-nhap/", {"username": "an@example.com", "password": "matkhau123"}, **BROWSER)
        self.assertEqual(ProductEvent.objects.get().user, user)

    def test_old_events_deleted(self):
        ProductEvent.objects.create(product=Product.objects.first(), kind="view", created_at=timezone.now() - timedelta(days=181))
        ProductEvent.objects.create(product=Product.objects.first(), kind="view")
        self.assertEqual(delete_old(), 1)


class SearchPanelTests(StoreCase):
    URL = "/tim-kiem/goi-y/"

    def test_empty_box_shows_trends_and_best_sellers(self):
        r = self.client.get(self.URL, **BROWSER)
        self.assertContains(r, "Xu hướng tìm kiếm")
        self.assertContains(r, "Bán chạy")
        self.assertNotContains(r, "Gợi ý cho bạn")

    def test_every_default_trend_has_results(self):
        for term in services.trending_searches():
            self.assertTrue(self.names(term), term)

    def test_viewed_products_personalise_panel(self):
        self.client.get(Product.objects.get(code="MSIKT15").get_absolute_url(), **BROWSER)
        self.assertContains(self.client.get(self.URL, **BROWSER), "Gợi ý cho bạn")

    def test_unfinished_last_word_matches(self):
        for q in ("ipho", "iphone 1", "samsung gal", "lap"):
            self.assertTrue(self.client.get(self.URL, {"q": q}, **BROWSER).context["products"], q)

    def test_panel_and_results_page_agree_on_unfinished_word(self):
        for q in ("iph", "lap", "sa", "iphone 1", "samsung g", "tai ng"):
            self.assertTrue(self.names(q), q)

    def test_null_character_does_not_crash(self):
        for url in (self.URL, "/tim-kiem/"):
            self.assertEqual(self.client.get(url, {"q": "\0iphone"}, **BROWSER).status_code, 200)

    def test_one_customer_counts_once_after_login(self):
        user = User.objects.create_user("khach@example.com", "matkhau123", full_name="Khách")
        self.client.get("/tim-kiem/", {"q": "galaxy"}, **BROWSER)
        self.client.post("/tai-khoan/dang-nhap/", {"username": user.email, "password": "matkhau123"}, **BROWSER)
        self.client.get("/tim-kiem/", {"q": "galaxy"}, **BROWSER)
        self.assertEqual(SearchTerm.objects.get().visitor, f"user:{user.pk}")

    def test_no_match_and_escaped_input(self):
        r = self.client.get(self.URL, {"q": "<script>zzzz"}, **BROWSER)
        self.assertContains(r, "Chưa thấy sản phẩm nào")
        self.assertNotContains(r, "<script>zzzz")

    def test_trend_needs_three_visitors_with_results(self):
        for _ in range(2):
            self.client_class().get("/tim-kiem/", {"q": "Galaxy"}, **BROWSER)
        for _ in range(3):  # cùng một khách tìm lại nhiều lần chỉ tính một
            self.client.get("/tim-kiem/", {"q": "Asus"}, **BROWSER)
            self.client_class().get("/tim-kiem/", {"q": "zzzzqqqq"}, **BROWSER)
        self.assertEqual(SearchTerm.objects.count(), 3)
        self.assertNotIn("Galaxy", services.trending_searches())
        self.client_class().get("/tim-kiem/", {"q": "galaxy"}, **BROWSER)
        self.assertEqual(services.trending_searches()[0].lower(), "galaxy")

    def test_typing_is_not_recorded(self):
        self.client.get(self.URL, {"q": "iphone"}, **BROWSER)
        self.assertEqual(SearchTerm.objects.count(), 0)
