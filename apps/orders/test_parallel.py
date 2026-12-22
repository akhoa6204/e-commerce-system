"""Tranh chấp thật trên PostgreSQL: nhiều luồng, mỗi luồng một kết nối và transaction riêng."""
import threading

from django.core.management import call_command
from django.db import close_old_connections, connection, transaction
from django.test import TransactionTestCase

from apps.accounts.models import User
from apps.catalog.models import OptionColor, Product
from apps.promotions.models import Promotion, PromotionUsage
from apps.reviews.models import Review
from apps.tradein import services as tradein
from apps.tradein.models import DeviceType, TradeIn

from . import services
from .models import Order
from .pricing import quote


def run_together(*jobs):
    """Chạy các hàm cùng lúc, trả về kết quả hoặc lỗi của từng hàm."""
    barrier, results = threading.Barrier(len(jobs)), [None] * len(jobs)

    def worker(i, job):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            results[i] = job()
        except Exception as e:  # noqa: BLE001
            results[i] = e
        finally:
            connection.close()

    threads = [threading.Thread(target=worker, args=(i, job)) for i, job in enumerate(jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    return results


class ParallelTests(TransactionTestCase):
    def setUp(self):
        call_command("seed_demo", "--no-images", verbosity=0)
        self.users = [User.objects.create_user(f"k{i}@example.com", "matkhau123", full_name=f"Khách {i}") for i in range(4)]
        variants = OptionColor.objects.select_related("option__product").filter(price__gte=6_000_000).order_by("pk")
        by_product = {}
        for v in variants:
            by_product.setdefault(v.option.product_id, []).append(v)
        self.a, self.b = [vs for vs in by_product.values() if len(vs) >= 2][:2]
        OptionColor.objects.filter(pk__in=[v.pk for v in self.a + self.b]).update(stock=100)

    def place(self, lines, user=None, coupon=""):
        return services.place_order(lines=lines, quote=quote(lines, user=user, coupon_code=coupon), user=user,
                                    full_name="An", phone="0901234567", email="", payment_method="cod")

    def stock(self, v):
        return OptionColor.objects.get(pk=v.pk).stock

    def test_last_item_sold_once(self):
        v = self.a[0]
        Product.objects.filter(pk=v.option.product_id).update(allow_preorder=False)
        OptionColor.objects.filter(pk=v.pk).update(stock=1)
        results = run_together(*[lambda: self.place([(v, 1)])] * 4)
        self.assertEqual(sum(isinstance(r, Order) for r in results), 1, results)
        self.assertEqual(sum(isinstance(r, services.OutOfStock) for r in results), 3, results)
        self.assertEqual(self.stock(v), 0)

    def test_opposite_carts_do_not_deadlock(self):
        a1, a2, b1, b2 = *self.a[:2], *self.b[:2]
        for _ in range(5):
            results = run_together(
                lambda: self.place([(a1, 1), (b1, 1)]), lambda: self.place([(b2, 1), (a2, 1)]),
                lambda: self.place([(b1, 1), (a1, 1)]), lambda: self.place([(a2, 1), (b2, 1)]))
            self.assertTrue(all(isinstance(r, Order) for r in results), results)
        self.assertEqual([self.stock(v) for v in (a1, a2, b1, b2)], [90] * 4)

    def test_parallel_cancel_restores_stock_once(self):
        v = self.a[0]
        order = self.place([(v, 2)])
        run_together(*[lambda: services.change_status(Order.objects.get(pk=order.pk), Order.Status.CANCELLED)] * 4)
        self.assertEqual(self.stock(v), 100)

    def test_last_coupon_use_goes_to_one_order(self):
        promo = Promotion.objects.get(code="PIXEL200")
        Promotion.objects.filter(pk=promo.pk).update(usage_limit=promo.used_count + 1)
        v = self.a[0]
        q = quote([(v, 1)], user=self.users[0], coupon_code="PIXEL200")
        self.assertEqual(q.coupon_code, "PIXEL200")
        results = run_together(*[lambda u=u: services.place_order(
            lines=[(v, 1)], quote=q, user=u, full_name="An", phone="1", payment_method="cod") for u in self.users])
        self.assertEqual(sum(isinstance(r, Order) for r in results), 1, results)
        self.assertEqual(PromotionUsage.objects.filter(promotion=promo).count(), 1)
        self.assertEqual(self.stock(v), 99)

    def test_tradein_codes_are_unique(self):
        device = DeviceType.objects.first()

        def create():
            with transaction.atomic():
                return TradeIn.objects.create(code=tradein.generate_code(), device_type=device, model_name="Máy cũ")

        results = run_together(*[create] * 4)
        self.assertTrue(all(isinstance(r, TradeIn) for r in results), results)
        self.assertEqual(len({r.code for r in results}), 4)

    def test_parallel_reviews_all_counted(self):
        v = self.a[0]
        product = v.option.product
        items = []
        for u in self.users:
            items.append((u, self.place([(v, 1)], user=u).items.get()))
        before = Review.objects.filter(product=product, is_visible=True).count()

        def review(user, item):
            with transaction.atomic():
                Review.objects.create(user=user, product=product, variant=v, order_item=item, rating=5)
                product.__class__.objects.get(pk=product.pk).refresh_rating()

        results = run_together(*[lambda u=u, i=i: review(u, i) for u, i in items])
        self.assertEqual(results, [None] * 4)
        product.refresh_from_db()
        self.assertEqual(product.rating_count, before + 4)
