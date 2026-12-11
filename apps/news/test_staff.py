from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User

from .models import NewsSettings, Post, PostCategory


class StaffNewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.staff = User.objects.create_user("staff@x.vn", "matkhau123", full_name="Minh Anh", is_staff=True)

    def setUp(self):
        self.client.force_login(self.staff)
        self.cat = PostCategory.objects.first()

    def test_pages(self):
        post = Post.objects.first()
        for url in ["/quan-tri/tin-tuc/", "/quan-tri/tin-tuc/?status=draft", "/quan-tri/tin-tuc/viet-bai/", f"/quan-tri/tin-tuc/{post.pk}/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_draft_schedule_publish(self):
        data = {"title": "Bài thử nghiệm", "category": self.cat.pk, "content": "<p>Xin chào</p><script>x</script>", "cover_bg": "#EDE7DD"}
        self.client.post("/quan-tri/tin-tuc/viet-bai/", {**data, "action": "draft"})
        post = Post.objects.get(title="Bài thử nghiệm")
        self.assertEqual((post.status, post.slug), ("draft", "bai-thu-nghiem"))
        self.assertNotIn("script", post.content)
        r = self.client.post(f"/quan-tri/tin-tuc/{post.pk}/", {**data, "action": "schedule", "published_at": "2020-01-01T08:00"})
        self.assertContains(r, "tương lai")
        later = (timezone.localtime() + timezone.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        self.client.post(f"/quan-tri/tin-tuc/{post.pk}/", {**data, "action": "schedule", "published_at": later})
        post.refresh_from_db()
        self.assertEqual(post.status, "scheduled")
        self.client.post(f"/quan-tri/tin-tuc/{post.pk}/thao-tac/", {"action": "publish"})
        post.refresh_from_db()
        self.assertTrue(post.is_live)
        self.client.post(f"/quan-tri/tin-tuc/{post.pk}/thao-tac/", {"action": "hide"})
        self.client.logout()
        self.assertRedirects(self.client.get(post.get_absolute_url()), "/tin-tuc/")

    def test_duplicate_delete_categories_settings(self):
        post = Post.objects.published().first()
        self.client.post(f"/quan-tri/tin-tuc/{post.pk}/thao-tac/", {"action": "delete"})
        self.assertTrue(Post.objects.filter(pk=post.pk).exists())
        self.client.post(f"/quan-tri/tin-tuc/{post.pk}/thao-tac/", {"action": "duplicate"})
        copy = Post.objects.get(title=f"{post.title} (bản sao)")
        self.assertEqual(copy.status, "draft")
        self.client.post(f"/quan-tri/tin-tuc/{copy.pk}/thao-tac/", {"action": "delete"})
        self.assertFalse(Post.objects.filter(pk=copy.pk).exists())
        self.client.post("/quan-tri/tin-tuc/chuyen-muc/them/", {"name": "Hướng dẫn sửa chữa", "is_active": "on"})
        self.assertTrue(PostCategory.objects.filter(slug="huong-dan-sua-chua").exists())
        self.client.post("/quan-tri/tin-tuc/cai-dat/", {"show_in_menu": "on"})
        s = NewsSettings.load()
        self.assertEqual((s.show_in_menu, s.show_on_home, s.show_on_product), (True, False, False))
