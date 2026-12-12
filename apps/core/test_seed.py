from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from apps.marketing.models import Campaign
from apps.orders.models import Order
from apps.reviews.models import Review
from apps.tradein.models import TradeIn


class SeedSampleTests(TestCase):
    def test_seed_sample_is_complete_and_idempotent(self):
        out = StringIO()
        call_command("seed_sample", "--no-images", "--orders", "60", stdout=out, verbosity=0)
        self.assertEqual(Order.objects.count(), 60)
        self.assertTrue(Order.objects.filter(status=Order.Status.DELIVERED).exists())
        self.assertTrue(Review.objects.exists())
        self.assertTrue(TradeIn.objects.filter(status="collected").exists())
        self.assertEqual(Campaign.objects.count(), 4)
        call_command("seed_sample", "--no-images", stdout=out, verbosity=0)
        self.assertEqual(Order.objects.count(), 60)
