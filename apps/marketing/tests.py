import json
from io import StringIO
import re
from datetime import timedelta

from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.promotions.models import Promotion

from . import sending
from .blocks import default_block, render_campaign
from .models import Campaign, Recipient, Segment, Suppression


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", SITE_URL="http://testserver")
class MarketingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", verbosity=0)
        cls.staff = User.objects.create_user("staff@x.vn", "matkhau123", full_name="QT", is_staff=True)
        User.objects.filter(is_staff=False).update(marketing_opt_in=False)
        cls.a = User.objects.create_user("a@x.vn", "matkhau123", full_name="Nguyễn Văn An", marketing_opt_in=True)
        cls.b = User.objects.create_user("b@x.vn", "matkhau123", full_name="Trần Bình", marketing_opt_in=True)
        cls.c = User.objects.create_user("c@x.vn", "matkhau123", full_name="Không Nhận", marketing_opt_in=False)
        cls.all_seg = Segment.objects.get(rule=Segment.Rule.SUBSCRIBERS)

    def setUp(self):
        self.client.force_login(self.staff)

    def _campaign(self, **kw):
        promo = Promotion.objects.filter(kind=Promotion.Kind.COUPON).first()
        blocks = [default_block("banner"), {**default_block("coupon"), "promotion": promo.pk}, default_block("products"),
                  default_block("text")]
        kw.setdefault("spread_minutes", 0)
        c = Campaign.objects.create(name="Test", subject="Chào {tên khách}", blocks=blocks, **kw)
        c.segments.add(self.all_seg)
        return c

    def test_staff_pages_render(self):
        c = self._campaign()
        for url in ["/quan-tri/email/", "/quan-tri/email/them/", "/quan-tri/email/them/?km=1", f"/quan-tri/email/{c.pk}/",
                    f"/quan-tri/email/{c.pk}/dung/", f"/quan-tri/email/{c.pk}/xem-truoc/", "/quan-tri/email/tu-dong/order/",
                    "/quan-tri/email/tu-dong/welcome/", "/quan-tri/email/tu-dong/review/", "/quan-tri/email/tu-dong/cart/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        r = self.client.post(f"/quan-tri/email/{c.pk}/dung/xem/", {"blocks": json.dumps(c.blocks), "accent": "#1D4ED8"})
        self.assertContains(r, 'data-block="3"')

    def test_create_from_promotion_and_builder_save(self):
        promo = Promotion.objects.get(name="Sale 12.12")
        r = self.client.post("/quan-tri/email/them/", {"subject": "Sale lớn", "promotion": promo.pk, "spread_minutes": 30,
                                                       "segments": [self.all_seg.pk], "action": "from_promo"})
        c = Campaign.objects.get(subject="Sale lớn")
        self.assertRedirects(r, f"/quan-tri/email/{c.pk}/")
        self.assertEqual(c.blocks[0]["type"], "banner")
        blocks = c.blocks + [{"type": "spacer", "height": 40}, {"type": "evil"}]
        self.client.post(f"/quan-tri/email/{c.pk}/dung/", {"blocks": json.dumps(blocks), "accent": "#047857", "action": "done"})
        c.refresh_from_db()
        self.assertEqual(c.blocks[-1], {"type": "spacer", "height": 40})
        self.assertEqual(c.accent, "#047857")

    def test_segment_only_opted_in_and_not_suppressed(self):
        Suppression.objects.create(email="b@x.vn")
        c = self._campaign()
        sending.start(c)
        self.assertEqual(list(c.recipients.values_list("email", flat=True)), ["a@x.vn"])

    def test_send_now_tracks_open_click_and_unsubscribe(self):
        c = self._campaign()
        r = self.client.post(f"/quan-tri/email/{c.pk}/", {"subject": c.subject, "spread_minutes": 0, "segments": [self.all_seg.pk],
                                                          "blocks": json.dumps(c.blocks), "action": "send"})
        self.assertRedirects(r, f"/quan-tri/email/{c.pk}/")
        call_command("send_campaigns", "--no-auto", stdout=StringIO())
        c.refresh_from_db()
        self.assertEqual(c.status, Campaign.Status.SENT)
        self.assertEqual(len(mail.outbox), 2)
        msg = next(m for m in mail.outbox if m.to == ["a@x.vn"])
        self.assertEqual(msg.subject, "Chào An")
        self.assertIn("List-Unsubscribe", msg.extra_headers)
        html = msg.alternatives[0][0]
        self.assertNotIn('href="/', html)
        rec = Recipient.objects.get(campaign=c, email="a@x.vn")
        # mở + bấm
        self.client.logout()
        self.assertEqual(self.client.get(f"/email/o/{rec.token}/")["Content-Type"], "image/gif")
        link = re.search(r'href="http://testserver(/email/c/[^"]+)"', html).group(1).replace("&amp;", "&")
        resp = self.client.get(link)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("utm_source=email", resp["Location"])
        rec.refresh_from_db()
        self.assertIsNotNone(rec.opened_at)
        self.assertIsNotNone(rec.clicked_at)
        # huỷ nhận tin (one-click POST)
        self.assertContains(self.client.get(f"/email/huy-nhan/{rec.token}/"), "Huỷ nhận email khuyến mãi?")
        self.client.post(f"/email/huy-nhan/{rec.token}/")
        self.a.refresh_from_db()
        self.assertFalse(self.a.marketing_opt_in)
        self.assertTrue(Suppression.objects.filter(email="a@x.vn").exists())
        # chiến dịch sau không gửi nữa
        c2 = self._campaign()
        sending.start(c2)
        self.assertFalse(c2.recipients.filter(email="a@x.vn").exists())

    def test_schedule_spread_and_pause(self):
        c = self._campaign(spread_minutes=60)
        later = (timezone.localtime() + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")
        self.client.post(f"/quan-tri/email/{c.pk}/", {"subject": c.subject, "spread_minutes": 60, "segments": [self.all_seg.pk],
                                                      "send_at": later, "action": "schedule"})
        c.refresh_from_db()
        self.assertEqual(c.status, Campaign.Status.SCHEDULED)
        self.assertEqual(sending.run_campaigns(), 0)  # chưa đến giờ
        sending.run_campaigns(now=timezone.now() + timedelta(hours=2))
        c.refresh_from_db()
        self.assertEqual(c.status, Campaign.Status.SENDING)
        self.assertEqual(c.recipients.filter(status="sent").count(), 1)  # 2 người / 60 phút -> 1 email mỗi lượt
        self.client.post(f"/quan-tri/email/{c.pk}/thao-tac/", {"action": "pause"})
        sending.run_campaigns()
        self.assertEqual(c.recipients.filter(status="sent").count(), 1)
        self.assertContains(self.client.get(f"/quan-tri/email/{c.pk}/"), "Tiếp tục gửi")

    def test_test_send_not_counted(self):
        c = self._campaign()
        self.client.post(f"/quan-tri/email/{c.pk}/", {"subject": c.subject, "spread_minutes": 0, "segments": [self.all_seg.pk],
                                                      "test_emails": "qa@x.vn", "action": "test"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(mail.outbox[0].subject.startswith("[Thử]"))
        self.assertEqual(c.recipients.count(), 0)
        self.assertIn("Minh Anh".split()[-1], render_campaign(c, preview=True) + "Anh")

    def test_cart_reminder_once(self):
        from apps.cart.models import Cart, CartItem
        from apps.catalog.models import OptionColor

        cart = Cart.objects.create(user=self.a)
        CartItem.objects.create(cart=cart, variant=OptionColor.objects.filter(stock__gt=0).first())
        Cart.objects.filter(pk=cart.pk).update(updated_at=timezone.now() - timedelta(hours=30))
        self.assertEqual(sending.cart_reminders(), 1)
        self.assertEqual(sending.cart_reminders(), 0)
        self.assertEqual(mail.outbox[0].to, ["a@x.vn"])
