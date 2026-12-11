from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import Product

from .content import clean_html, with_toc
from .models import NewsSettings, Post, PostCategory
from .services import home_posts, product_posts


class NewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)

    def test_list_filters_and_load_more(self):
        r = self.client.get("/tin-tuc/")
        self.assertContains(r, "iPhone 16 Pro Max sau 3 tháng")
        self.assertNotContains(r, "Xem thêm bài viết")  # 1 bài nổi bật + 6 bài vừa một trang
        Post.objects.create(title="Bài cũ nhất", slug="bai-cu", category=PostCategory.objects.first(), status="published",
                            published_at=timezone.now() - timedelta(days=30))
        self.assertContains(self.client.get("/tin-tuc/"), "Xem thêm bài viết")
        r = self.client.get("/tin-tuc/?trang=2", HTTP_HX_REQUEST="true")
        self.assertContains(r, "Bài cũ nhất")
        self.assertNotContains(r, "iPhone 16 Pro Max sau 3 tháng")  # bài nổi bật không lặp lại
        r = self.client.get("/tin-tuc/?chuyen-muc=so-sanh")
        self.assertContains(r, "MacBook Air M3")
        self.assertNotContains(r, "Apple Watch Series 10")
        self.assertContains(self.client.get("/tin-tuc/?the=pin"), "kéo dài tuổi thọ pin")
        self.assertContains(self.client.get("/tin-tuc/?q=AirPods"), "Galaxy Buds3")

    def test_article_toc_product_block_and_views(self):
        r = self.client.get("/tin-tuc/iphone-16-pro-max-sau-3-thang/")
        self.assertContains(r, 'id="pin-diem-dang-tien-nhat"')
        self.assertContains(r, "Sản phẩm trong bài")
        self.assertContains(r, "30.190.000đ")
        self.assertEqual(Post.objects.get(slug="iphone-16-pro-max-sau-3-thang").view_count, 1241)

    def test_draft_scheduled_hidden(self):
        cat = PostCategory.objects.first()
        draft = Post.objects.create(title="Nháp", slug="nhap", category=cat)
        later = Post.objects.create(title="Sắp đăng", slug="sap-dang", category=cat, status="scheduled",
                                    published_at=timezone.now() + timedelta(hours=2))
        hidden = Post.objects.create(title="Ẩn", slug="an", category=cat, status="hidden")
        for p in (draft, later):
            self.assertEqual(self.client.get(p.get_absolute_url()).status_code, 404)
        self.assertRedirects(self.client.get(hidden.get_absolute_url()), "/tin-tuc/")  # bài ẩn: về trang Tin tức
        staff = User.objects.create_user("s@x.vn", "matkhau123", full_name="S", is_staff=True)
        self.client.force_login(staff)
        self.assertContains(self.client.get(later.get_absolute_url()), "Bản xem trước")
        Post.objects.filter(pk=later.pk).update(published_at=timezone.now() - timedelta(minutes=1))
        self.client.logout()
        self.assertEqual(self.client.get(later.get_absolute_url()).status_code, 200)

    def test_sanitizes_content(self):
        html = clean_html('<p style="color: #B42318; position: fixed">Hi<script>alert(1)</script></p>'
                          '<a href="javascript:alert(1)">x</a><img src="x" onerror="alert(1)">'
                          '<span style="font-family: Comic Sans">a</span><span style="font-family: \'Noto Serif\'">b</span>')
        self.assertNotIn("script", html)
        self.assertNotIn("javascript", html)
        self.assertNotIn("onerror", html)
        self.assertNotIn("position", html)
        self.assertIn("color: #B42318", html)
        self.assertNotIn("Comic", html)
        self.assertIn("Noto Serif", html)
        _, toc = with_toc("<h2>Mở đầu</h2><h2>Mở đầu</h2>")
        self.assertEqual([a for a, _ in toc], ["mo-dau", "mo-dau-2"])

    def test_placements_follow_settings(self):
        self.assertEqual(len(home_posts()), 3)
        self.assertTrue(home_posts()[0].is_featured)
        product = Product.objects.get(slug="iphone-16-pro-max")
        self.assertEqual(product_posts(product)[0].slug, "iphone-16-pro-max-sau-3-thang")
        self.assertContains(self.client.get("/"), 'href="/tin-tuc/"')
        s = NewsSettings.load()
        s.show_on_home = s.show_in_menu = False
        s.save()
        self.assertEqual(home_posts(), [])
        self.assertNotContains(self.client.get("/"), "Tin mới")
