import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from apps.accounts.models import User
from apps.catalog.models import OptionColor
from apps.orders.models import Order, OrderItem

from .models import Review

MEDIA = tempfile.mkdtemp()


def png(name="a.png"):
    buf = BytesIO()
    Image.new("RGB", (10, 10), "red").save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=MEDIA, STORAGES={"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                                              "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})
class ReviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.user = User.objects.create_user("an@example.com", "matkhau123", full_name="Nguyễn Văn An", phone="0901234567")
        v1, v2 = OptionColor.objects.select_related("option__product")[:2]
        cls.order = Order.objects.create(code="PH-261201-0001", user=cls.user, full_name="An", phone="0901234567",
                                         status=Order.Status.DELIVERED, delivered_at=timezone.now(), total=1)
        cls.items = [OrderItem.objects.create(order=cls.order, variant=v, product_name=v.option.product.name,
                                              variant_label=v.variant_label, unit_price=v.price) for v in (v1, v2)]

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.client.force_login(self.user)

    def url(self):
        return f"/tai-khoan/danh-gia/don/{self.order.code}/"

    def test_pending_list_and_form(self):
        r = self.client.get("/tai-khoan/danh-gia/")
        self.assertContains(r, "Đánh giá 2 sản phẩm")
        self.assertContains(self.client.get(self.url()), "Gửi đánh giá")

    def test_submit_partial_then_rest(self):
        a, b = self.items
        r = self.client.post(self.url(), {f"rating_{a.pk}": "5", f"content_{a.pk}": "Máy đẹp", f"images_{a.pk}": [png(), png("b.png")]})
        self.assertRedirects(r, "/tai-khoan/danh-gia/")
        review = Review.objects.get(order_item=a)
        self.assertEqual(review.images.count(), 2)
        product = a.variant.option.product
        product.refresh_from_db()
        self.assertEqual((product.rating_count, product.rating_avg), (1, 5))
        self.order.refresh_from_db()
        self.assertFalse(self.order.has_review)
        # Gửi lại: sản phẩm đã đánh giá không được đánh giá lần hai
        self.client.post(self.url(), {f"rating_{a.pk}": "1", f"rating_{b.pk}": "4"})
        self.assertEqual(Review.objects.filter(order_item=a).count(), 1)
        self.order.refresh_from_db()
        self.assertTrue(self.order.has_review)
        self.assertRedirects(self.client.get(self.url()), self.order.get_absolute_url(), fetch_redirect_response=False)

    def test_requires_a_rating(self):
        r = self.client.post(self.url(), {})
        self.assertContains(r, "Hãy chấm sao ít nhất một sản phẩm.")
        self.assertFalse(Review.objects.exists())

    def test_rejects_non_image(self):
        a = self.items[0]
        bad = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
        r = self.client.post(self.url(), {f"rating_{a.pk}": "5", f"images_{a.pk}": bad})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Review.objects.exists())

    def test_expired_window_and_other_user(self):
        Order.objects.filter(pk=self.order.pk).update(delivered_at=timezone.now() - timedelta(days=31))
        self.assertEqual(self.client.get(self.url()).status_code, 302)
        other = User.objects.create_user("b@example.com", "matkhau123", full_name="B")
        self.client.force_login(other)
        self.assertEqual(self.client.get(self.url()).status_code, 404)

    def test_product_page_and_filters(self):
        a = self.items[0]
        self.client.post(self.url(), {f"rating_{a.pk}": "4", f"content_{a.pk}": "Pin tốt"})
        product = a.variant.option.product
        r = self.client.get(product.get_absolute_url())
        self.assertContains(r, "Pin tốt")
        self.assertContains(r, "1 đánh giá")
        r = self.client.get(f"/danh-gia/san-pham/{product.pk}/?loc=5")
        self.assertNotContains(r, "Pin tốt")
        r = self.client.get(f"/danh-gia/san-pham/{product.pk}/?loc=4")
        self.assertContains(r, "Pin tốt")

    def test_edit_within_window(self):
        a = self.items[0]
        self.client.post(self.url(), {f"rating_{a.pk}": "3"})
        review = Review.objects.get()
        r = self.client.post(f"/tai-khoan/danh-gia/{review.pk}/sua/", {"rating": "5", "content": "Đổi ý, rất tốt"})
        self.assertEqual(r.status_code, 302)
        review.refresh_from_db()
        self.assertEqual(review.rating, 5)
        Review.objects.filter(pk=review.pk).update(created_at=timezone.now() - timedelta(days=8))
        self.assertEqual(self.client.get(f"/tai-khoan/danh-gia/{review.pk}/sua/").status_code, 302)
