"""python manage.py seed_sample — bộ dữ liệu mẫu đầy đủ để chạy thử và demo.

Gồm: dữ liệu cửa hàng (seed_demo), tài khoản quản trị/nhân viên, ~40 khách hàng kèm địa chỉ, ~170 đơn hàng trong 4 tháng
(đủ trạng thái, kênh web và tại quầy), đánh giá có phản hồi, giỏ hàng, phiếu thu cũ, chiến dịch email đã gửi/hẹn giờ/nháp.
Chạy lại không tạo trùng. Số liệu ngẫu nhiên nhưng cố định (random seed) nên mỗi lần chạy ra giống nhau.
"""
import random
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Address
from apps.cart.models import Cart, CartItem
from apps.catalog.models import OptionColor, Product
from apps.marketing.models import Campaign, Recipient, Segment
from apps.marketing.blocks import default_block, from_promotion
from apps.orders.models import Order, OrderAdjustment, OrderEvent, OrderItem
from apps.promotions.models import Promotion
from apps.reviews.models import Review
from apps.tradein.models import TradeIn, TradePrice

PASSWORD = "matkhau123"
LAST = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý"]
MIDDLE = ["Văn", "Thị", "Minh", "Ngọc", "Thanh", "Quốc", "Gia", "Hoài", "Đức", "Thu", "Bảo", "Hữu"]
FIRST = ["An", "Bình", "Châu", "Dũng", "Giang", "Hà", "Hải", "Hạnh", "Hiếu", "Hoa", "Huy", "Khánh", "Khoa", "Lan", "Linh", "Long",
         "Mai", "Nam", "Nhi", "Phong", "Phúc", "Quân", "Quỳnh", "Sơn", "Tâm", "Thảo", "Thắng", "Trang", "Trung", "Tú", "Tuấn", "Vy", "Yến"]
ADDRESSES = [
    ("TP. Hồ Chí Minh", "Quận 1", "Phường Bến Nghé", "Lê Thánh Tôn"), ("TP. Hồ Chí Minh", "Quận 3", "Phường Võ Thị Sáu", "Nam Kỳ Khởi Nghĩa"),
    ("TP. Hồ Chí Minh", "Quận 7", "Phường Tân Phong", "Nguyễn Lương Bằng"), ("TP. Hồ Chí Minh", "TP. Thủ Đức", "Phường Thảo Điền", "Quốc Hương"),
    ("TP. Hồ Chí Minh", "Quận Bình Thạnh", "Phường 25", "Điện Biên Phủ"), ("TP. Hồ Chí Minh", "Quận Tân Bình", "Phường 4", "Cộng Hoà"),
    ("Hà Nội", "Quận Hoàn Kiếm", "Phường Tràng Tiền", "Hàng Bài"), ("Hà Nội", "Quận Cầu Giấy", "Phường Dịch Vọng", "Xuân Thuỷ"),
    ("Hà Nội", "Quận Đống Đa", "Phường Láng Hạ", "Thái Hà"), ("Đà Nẵng", "Quận Hải Châu", "Phường Thạch Thang", "Lê Duẩn"),
    ("Cần Thơ", "Quận Ninh Kiều", "Phường Tân An", "Hai Bà Trưng"), ("Bình Dương", "TP. Thủ Dầu Một", "Phường Phú Cường", "Yersin"),
]
REVIEWS = {
    5: ["Máy đẹp, hàng chính hãng, giao nhanh hơn dự kiến. Nhân viên tư vấn nhiệt tình.", "Rất hài lòng, đóng gói cẩn thận, có kiểm tra máy trước khi nhận.",
        "Dùng được một tuần, pin tốt, màn hình đẹp. Sẽ ủng hộ tiếp.", "Giá tốt hơn nhiều chỗ, được tặng thêm ốp lưng và dán màn hình.",
        "Shop giao 2 giờ đúng hẹn, kích hoạt bảo hành điện tử ngay tại chỗ."],
    4: ["Sản phẩm tốt, giao hơi trễ một ngày nhưng shop có gọi báo trước.", "Hàng ổn, hộp hơi móp nhẹ góc nhưng máy bên trong nguyên vẹn.",
        "Chất lượng đúng mô tả. Mong shop có thêm quà tặng kèm.", "Máy chạy mượt, chỉ hơi nóng khi chơi game lâu."],
    3: ["Sản phẩm tạm ổn so với giá. Hướng dẫn sử dụng hơi sơ sài.", "Giao hàng chậm, phải gọi hỏi hai lần mới có thông tin."],
    2: ["Pin tụt nhanh hơn mình nghĩ, đang liên hệ shop để kiểm tra."],
    1: ["Giao nhầm màu, phải đổi lại mất thêm 3 ngày."],
}
REPLIES = ["Cảm ơn anh/chị đã tin chọn Pixel House! Chúc anh/chị dùng máy vui vẻ.",
           "Pixel House cảm ơn góp ý của anh/chị. Bộ phận giao hàng đã ghi nhận để cải thiện.",
           "Rất tiếc về trải nghiệm chưa tốt. Nhân viên CSKH sẽ gọi lại trong hôm nay để hỗ trợ anh/chị."]
CANCEL_REASONS = ["Khách đổi ý, muốn mua phiên bản khác", "Không liên hệ được khách", "Khách đặt trùng đơn", "Quá hạn chuyển khoản"]


class Command(BaseCommand):
    help = "Tạo bộ dữ liệu mẫu đầy đủ (khách hàng, đơn hàng, đánh giá, thu cũ, email). Chạy lại không tạo trùng."

    def add_arguments(self, parser):
        parser.add_argument("--no-images", action="store_true", help="Không tải ảnh sản phẩm mẫu")
        parser.add_argument("--orders", type=int, default=170)

    def handle(self, *args, **opts):
        call_command("seed_demo", *(["--no-images"] if opts["no_images"] else []), verbosity=opts["verbosity"])
        self.rng = random.Random(1212)
        self.now = timezone.now()
        with transaction.atomic():
            self.staff = self._staff()
            if get_user_model().objects.filter(email="an@example.com", orders__isnull=False).exists():
                self.stdout.write("Dữ liệu khách hàng và đơn hàng đã có, bỏ qua.")
                return
            customers = self._customers()
            orders = self._orders(customers, opts["orders"])
            n_reviews = self._reviews(orders)
            self._carts(customers)
            n_trade = self._tradeins(customers)
            n_mail = self._campaigns()
        self.stdout.write(self.style.SUCCESS(
            f"Đã tạo {len(customers)} khách hàng, {len(orders)} đơn hàng, {n_reviews} đánh giá, {n_trade} phiếu thu cũ, {n_mail} chiến dịch email."))
        self.stdout.write("Đăng nhập quản trị: admin@pixelhouse.vn / admin12345 · nhân viên: nhanvien@pixelhouse.vn / "
                          f"{PASSWORD} · khách: an@example.com / {PASSWORD}")

    # ---------- Tài khoản ----------

    def _staff(self):
        User = get_user_model()
        admin = User.objects.filter(email="admin@pixelhouse.vn").first()
        if not admin:
            admin = User.objects.create_superuser("admin@pixelhouse.vn", "admin12345", full_name="Quản trị viên")
        if not User.objects.filter(email="nhanvien@pixelhouse.vn").exists():
            User.objects.create_user("nhanvien@pixelhouse.vn", PASSWORD, full_name="Lê Thu Hà", is_staff=True, phone="0903000111")
        return admin

    def _customers(self):
        User = get_user_model()
        rng, out, used = self.rng, [], set()
        fixed = [("an@example.com", "Nguyễn Văn An")]
        while len(fixed) < 40:
            name = f"{rng.choice(LAST)} {rng.choice(MIDDLE)} {rng.choice(FIRST)}"
            if name in used:
                continue
            used.add(name)
            slug = name.split()[-1].lower()
            plain = slug.translate(str.maketrans("àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ",
                                                 "aaaaaaaaaaaaaaaaadeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyy"))
            fixed.append((f"{plain}{len(fixed):02d}@example.com", name))
        for i, (email, name) in enumerate(fixed):
            user = User.objects.filter(email=email).first()
            if not user:
                user = User.objects.create_user(email, PASSWORD, full_name=name, phone=f"09{rng.randint(10000000, 99999999)}",
                                                marketing_opt_in=i == 0 or rng.random() < 0.75)
                joined = self.now - timedelta(days=rng.randint(5, 360), hours=rng.randint(0, 23))
                User.objects.filter(pk=user.pk).update(date_joined=joined)
            if not user.addresses.exists():
                prov, dist, ward, street = rng.choice(ADDRESSES)
                Address.objects.create(user=user, full_name=user.full_name, phone=user.phone, street=f"{rng.randint(1, 250)} {street}",
                                       ward=ward, district=dist, province=prov, is_default=True)
            if i == 0:
                self._account_extras(user)
            out.append(user)
        locked = out[-1]
        locked.is_active = False
        locked.save(update_fields=["is_active"])
        return out

    def _account_extras(self, user):
        """Khách mẫu có thêm địa chỉ công ty, thông tin xuất hoá đơn và vài mã giảm giá đã lưu."""
        from apps.accounts.models import InvoiceProfile

        if user.addresses.count() < 2:
            Address.objects.create(user=user, full_name=user.full_name, phone=user.phone, street="Tầng 8, 45 Lê Duẩn",
                                   ward="Phường Bến Nghé", district="Quận 1", province="TP. Hồ Chí Minh", label=Address.Label.OFFICE)
        if not user.invoice_profiles.exists():
            InvoiceProfile.objects.create(user=user, company_name="Công ty TNHH Pixel Demo", tax_code="0312345678",
                                          email="ketoan@example.com", address="45 Lê Duẩn, Phường Bến Nghé, Quận 1, TP. Hồ Chí Minh",
                                          last_used_at=self.now - timedelta(days=12))
        from apps.promotions.models import SavedCoupon

        for promo in Promotion.objects.filter(code__isnull=False):
            SavedCoupon.objects.get_or_create(user=user, promotion=promo)

    # ---------- Đơn hàng ----------

    def _variants(self):
        rows = list(OptionColor.objects.filter(is_active=True, option__product__is_active=True).select_related("option__product__category"))
        weights = [3 if v.option.product.category.slug in ("dien-thoai", "phu-kien", "am-thanh") else 2 if v.option.product.category.slug == "laptop" else 1
                   for v in rows]
        return rows, weights

    def _orders(self, customers, count):
        rng = self.rng
        variants, weights = self._variants()
        coupon = Promotion.objects.filter(code="PIXEL200").first()
        stores = [s for _, s in settings.STORE["pickup_stores"]]
        per_day, orders, times = {}, [], []
        today_open = timezone.localtime(self.now).replace(hour=8, minute=0, second=0, microsecond=0)
        for _ in range(count):  # giờ mở cửa 8:00 – 22:00 theo giờ Việt Nam, đơn mới dày hơn đơn cũ
            age = min(int(rng.expovariate(1 / 30)), 120)
            t = timezone.localtime(self.now - timedelta(days=age)).replace(hour=rng.randint(8, 21), minute=rng.randint(0, 59))
            if t > self.now:
                t = max(today_open, self.now - timedelta(minutes=rng.randint(5, 180))) if self.now > today_open else t - timedelta(days=1)
            times.append(t)
        for created in sorted(times):
            age = (self.now - created).days
            pos = rng.random() < 0.2
            user = None if (pos and rng.random() < 0.6) or rng.random() < 0.15 else rng.choice(customers[:-1])
            lines = {}
            for v in rng.choices(variants, weights, k=1 if rng.random() < 0.7 else 2):
                lines[v] = lines.get(v, 0) + (2 if v.option.product.category.slug == "phu-kien" and rng.random() < 0.2 else 1)
            subtotal = sum(v.price * q for v, q in lines.items())
            discount = Decimal(200000) if coupon and subtotal >= 5_000_000 and rng.random() < 0.25 else Decimal(0)
            ship = Decimal(0) if pos or subtotal >= 500_000 else Decimal(30000)
            name = user.full_name if user else f"{rng.choice(LAST)} {rng.choice(MIDDLE)} {rng.choice(FIRST)}"
            phone = (user.phone if user else "") or f"09{rng.randint(10000000, 99999999)}"
            addr = user.addresses.first() if user else None
            day = timezone.localtime(created).date()
            per_day[day] = per_day.get(day, 0) + 1
            status, pay_status = self._status(age, pos)
            method = (rng.choice([Order.Payment.CASH, Order.Payment.CARD]) if pos else
                      Order.Payment.BANK if rng.random() < 0.45 else Order.Payment.COD)
            pickup = not pos and rng.random() < 0.15
            order = Order.objects.create(
                user=user, channel=Order.Channel.POS if pos else Order.Channel.ONLINE,
                created_by=self.staff if pos else None, status=status, full_name=name, phone=phone, email=user.email if user else "",
                fulfillment=Order.Fulfillment.PICKUP if pos or pickup else Order.Fulfillment.DELIVERY,
                speed=Order.Speed.EXPRESS if not pos and rng.random() < 0.15 else Order.Speed.STANDARD,
                address="" if pos or pickup or not addr else f"{addr.street}, {addr.ward}, {addr.district}, {addr.province}",
                province=addr.province if addr else "TP. Hồ Chí Minh", store=rng.choice(stores) if pos or pickup else "",
                carrier="" if pos or pickup else rng.choice(["GHN", "GHTK", "Viettel Post"]),
                payment_method=method, subtotal=subtotal, discount_total=discount, shipping_fee=ship,
                total=subtotal - discount + ship, coupon_code="PIXEL200" if discount else "",
            )
            for v, q in lines.items():
                img = v.image
                OrderItem.objects.create(order=order, variant=v, product_name=v.option.product.name, variant_label=v.variant_label, sku=v.sku,
                                         image_url=img.url if img else "", unit_price=v.price, compare_price=v.compare_price, quantity=q)
            if discount:
                OrderAdjustment.objects.create(order=order, label="Mã PIXEL200", amount=-discount, kind="coupon", ref="PIXEL200")
            self._timeline(order, created, status, pay_status, pos)
            orders.append(order)
        return orders

    def _status(self, age, pos):
        r = self.rng.random()
        if pos:
            return Order.Status.DELIVERED, Order.PaymentStatus.PAID
        if age >= 6:
            return (Order.Status.CANCELLED, None) if r < 0.08 else (Order.Status.DELIVERED, Order.PaymentStatus.PAID)
        if age >= 2:
            return [(Order.Status.SHIPPING, None), (Order.Status.DELIVERED, Order.PaymentStatus.PAID), (Order.Status.CANCELLED, None)][
                0 if r < 0.45 else 1 if r < 0.92 else 2]
        return [(Order.Status.PENDING, None), (Order.Status.PROCESSING, None), (Order.Status.SHIPPING, None)][0 if r < 0.4 else 1 if r < 0.8 else 2]

    def _timeline(self, order, created, status, pay_status, pos):
        rng, S = self.rng, Order.Status
        fields = {"created_at": created}
        events = [(created, "Đơn hàng được tạo" + (" tại quầy" if pos else ""))]
        t = created
        if pos:
            fields.update(confirmed_at=t, delivered_at=t, paid_at=t, payment_status=Order.PaymentStatus.PAID)
            events.append((t, "Đã thanh toán tại quầy"))
        else:
            if order.payment_method == Order.Payment.BANK and status != S.CANCELLED:
                paid = t + timedelta(minutes=rng.randint(2, 25))
                fields.update(paid_at=paid, payment_status=Order.PaymentStatus.PAID, payment_due_at=created + timedelta(minutes=30))
                events.append((paid, "SePay: đã nhận đủ tiền chuyển khoản"))
            if status in (S.PROCESSING, S.SHIPPING, S.DELIVERED):
                t = t + timedelta(minutes=rng.randint(10, 90))
                fields["confirmed_at"] = t
                events.append((t, "Đã xác nhận đơn"))
            if status in (S.SHIPPING, S.DELIVERED):
                t = t + timedelta(hours=rng.randint(3, 20))
                fields.update(shipped_at=t, tracking_code=f"{order.carrier[:3].upper() or 'PH'}{rng.randint(10**8, 10**9 - 1)}")
                events.append((t, "Đã giao cho đơn vị vận chuyển"))
            if status == S.DELIVERED:
                t = t + timedelta(hours=rng.randint(4, 60) if order.speed == Order.Speed.STANDARD else 2)
                t = min(t, self.now - timedelta(minutes=5))
                fields["delivered_at"] = t
                if order.payment_method == Order.Payment.COD:
                    fields.update(paid_at=t, payment_status=Order.PaymentStatus.PAID)
                events.append((t, "Giao hàng thành công"))
            if status == S.CANCELLED:
                t = t + timedelta(hours=rng.randint(1, 30))
                reason = rng.choice(CANCEL_REASONS)
                fields.update(cancelled_at=t, cancel_reason=reason, cancelled_by=self.staff)
                events.append((t, f"Đã huỷ: {reason}"))
        Order.objects.filter(pk=order.pk).update(**fields)
        for at, msg in events:
            OrderEvent.objects.create(order=order, message=msg, actor=self.staff if "xác nhận" in msg or "huỷ" in msg else None, created_at=at)

    # ---------- Đánh giá, giỏ hàng ----------

    def _reviews(self, orders):
        rng, n, touched = self.rng, 0, set()
        for order in orders:
            order.refresh_from_db()
            if order.status != Order.Status.DELIVERED or not order.user_id or rng.random() > 0.55:
                continue
            for item in order.items.select_related("variant__option__product"):
                product = item.product
                if not product or Review.objects.filter(user=order.user, product=product).exists():
                    continue
                rating = rng.choices([5, 4, 3, 2, 1], [55, 28, 10, 4, 3])[0]
                review = Review.objects.create(user=order.user, product=product, variant=item.variant, order_item=item, rating=rating,
                                               content=rng.choice(REVIEWS[rating]))
                at = order.delivered_at + timedelta(days=rng.randint(1, 6), hours=rng.randint(0, 10))
                upd = {"created_at": min(at, self.now)}
                if rating <= 3 or rng.random() < 0.3:
                    upd.update(reply=REPLIES[0] if rating >= 4 else rng.choice(REPLIES[1:]), replied_by=self.staff,
                               replied_at=min(at + timedelta(hours=rng.randint(1, 20)), self.now))
                Review.objects.filter(pk=review.pk).update(**upd)
                touched.add(product.pk)
                n += 1
            Order.objects.filter(pk=order.pk).update(has_review=True, review_invited_at=order.delivered_at + timedelta(days=3))
        for p in Product.objects.filter(pk__in=touched):
            p.refresh_rating()
        return n

    def _carts(self, customers):
        variants, _ = self._variants()
        for user in self.rng.sample(customers[1:-1], 6):
            cart, _ = Cart.objects.get_or_create(user=user)
            for v in self.rng.sample(variants, self.rng.randint(1, 2)):
                CartItem.objects.get_or_create(cart=cart, variant=v)
            Cart.objects.filter(pk=cart.pk).update(updated_at=self.now - timedelta(hours=self.rng.randint(2, 70)))

    # ---------- Thu cũ ----------

    def _tradeins(self, customers):
        rng, n = self.rng, 0
        prices = list(TradePrice.objects.select_related("device_type", "brand")[:40])
        if not prices:
            return 0
        new_phones = list(OptionColor.objects.filter(option__product__category__slug="dien-thoai", stock__gt=0)[:10])
        used = set()
        plan = ["collected"] * 6 + ["quoted"] * 2 + ["pending"] * 3 + ["declined", "cancelled"]
        for i, status in enumerate(plan):
            row = rng.choice(prices)
            user = rng.choice(customers[:-1]) if rng.random() < 0.6 else None
            grade = rng.choice("AAB" if status == "collected" else "ABC")
            base = {"A": row.price_a, "B": row.price_b, "C": row.price_c}[grade]
            ded = Decimal(rng.choice([0, 0, 200000, 300000, 500000])) if status != "pending" else Decimal(0)
            pos_order = None
            if status == "collected":
                pos_order = (Order.objects.filter(channel=Order.Channel.POS, items__variant__option__product__category__slug="dien-thoai",
                                                  tradeins__isnull=True).exclude(pk__in=used).order_by("-created_at").first())
            if pos_order:
                used.add(pos_order.pk)
                created = pos_order.created_at - timedelta(minutes=35)
            else:
                created = timezone.localtime(self.now - timedelta(days=rng.randint(1, 45))).replace(hour=rng.randint(9, 20))
            day = timezone.localtime(created)
            code = f"TC-{day:%d%m}-{i + 1:03d}"
            if TradeIn.objects.filter(code=code).exists():
                continue
            slip = TradeIn.objects.create(
                code=code, status=status, channel=TradeIn.Channel.ONLINE if status == "pending" else TradeIn.Channel.COUNTER,
                user=user, full_name=user.full_name if user else f"{rng.choice(LAST)} {rng.choice(MIDDLE)} {rng.choice(FIRST)}",
                phone=(user.phone if user else "") or f"09{rng.randint(10000000, 99999999)}",
                store="Pixel House Quận 1 · 12 Nguyễn Trãi, P. Bến Thành",
                appointment_at=self.now + timedelta(days=rng.randint(1, 4), hours=rng.randint(1, 6)) if status == "pending" else None,
                device_type=row.device_type, brand=row.brand, price_row=row, model_name=row.model_name, variant=row.variant,
                info={"imei": f"35{rng.randint(10**12, 10**13 - 1)}", "color": rng.choice(["Đen", "Trắng", "Xanh", "Tím"])},
                results=[] if status == "pending" else [
                    {"item": "Màn hình", "option": "Đẹp, không xước" if not ded else "Xước nhẹ", "amount": int(ded), "grade": grade, "reject": False}],
                grade="" if status == "pending" else grade, base_price=0 if status == "pending" else base,
                deductions=ded, offer_price=0 if status == "pending" else max(base - ded, 0),
                bonus=1000000 if status == "collected" and new_phones else 0, bonus_label="Trợ giá lên đời" if status == "collected" else "",
                new_variant=rng.choice(new_phones) if status == "collected" and new_phones else None, created_by=self.staff,
                collected_at=created + timedelta(minutes=40) if status == "collected" else None,
            )
            TradeIn.objects.filter(pk=slip.pk).update(created_at=created)
            if pos_order:
                item = pos_order.items.filter(variant__option__product__category__slug="dien-thoai").first()
                credit = slip.offer_price + slip.bonus
                OrderAdjustment.objects.create(order=pos_order, label=f"Thu cũ {slip.model_name} ({slip.code})", amount=-credit,
                                               kind="tradein", ref=slip.code)
                Order.objects.filter(pk=pos_order.pk).update(discount_total=pos_order.discount_total + credit,
                                                             total=max(pos_order.total - credit, 0))
                TradeIn.objects.filter(pk=slip.pk).update(order=pos_order, new_variant=item.variant, collected_at=pos_order.created_at,
                                                          user=pos_order.user, full_name=pos_order.full_name, phone=pos_order.phone)
            n += 1
        return n

    # ---------- Email ----------

    def _campaigns(self):
        if Campaign.objects.exists():
            return 0
        rng = self.rng
        seg_all = Segment.objects.filter(rule=Segment.Rule.SUBSCRIBERS).first()
        seg_old = Segment.objects.filter(rule=Segment.Rule.OLD_DEVICE).first()
        sale = Promotion.objects.filter(name="Sale 12.12").first()
        coupon = Promotion.objects.filter(code="PIXEL200").first()
        User = get_user_model()
        subs = list(User.objects.filter(is_staff=False, is_active=True, marketing_opt_in=True))

        def blocks(title, eyebrow, bg="#111111"):
            out = [{**default_block("banner"), "eyebrow": eyebrow, "title": title, "bg": bg}]
            if coupon:
                out.append({**default_block("coupon"), "promotion": coupon.pk})
            out += [{**default_block("products"), "rule": "deals"}, default_block("perks")]
            return out

        made = 0
        for days, subject, eyebrow, open_p, click_p in [
            (45, "Black Friday: phụ kiện giảm đến 50%", "Chỉ 3 ngày 27 – 29/11", 0.41, 0.07),
            (18, "Laptop cho mùa thi: giảm thêm 5% cho sinh viên", "Học sinh, sinh viên", 0.47, 0.09),
        ]:
            start = self.now - timedelta(days=days)
            c = Campaign.objects.create(name=subject, subject=subject, preheader="Ưu đãi riêng cho thành viên Pixel House",
                                        blocks=blocks(subject.split(":")[0], eyebrow), status=Campaign.Status.SENT, send_at=start,
                                        started_at=start, finished_at=start + timedelta(minutes=30), spread_minutes=30, created_by=self.staff)
            c.segments.add(seg_all)
            for u in subs:
                opened = rng.random() < open_p
                clicked = opened and rng.random() < click_p / open_p
                sent = start + timedelta(minutes=rng.randint(0, 30))
                Recipient.objects.create(campaign=c, user=u, email=u.email, name=u.full_name, status=Recipient.Status.SENT, sent_at=sent,
                                         opened_at=sent + timedelta(hours=rng.randint(0, 20)) if opened else None,
                                         clicked_at=sent + timedelta(hours=rng.randint(0, 20), minutes=5) if clicked else None)
            # Một số khách bấm email rồi đặt hàng trong 3 ngày: để thống kê doanh thu từ email có số liệu
            for order in Order.objects.filter(user__in=subs, created_at__range=(start, start + timedelta(days=3))).exclude(
                    status=Order.Status.CANCELLED)[:5]:
                at = order.created_at - timedelta(hours=rng.randint(1, 5))
                c.recipients.filter(user=order.user_id).update(opened_at=at - timedelta(minutes=3), clicked_at=at)
            made += 1
        if sale:
            tomorrow = timezone.localtime(self.now + timedelta(days=1)).replace(hour=7, minute=0, second=0, microsecond=0)
            c = Campaign.objects.create(name="Sale 12.12", subject="Sale 12.12: giảm đến 50%, thêm mã 200K cho {tên khách}",
                                        preheader="Chỉ hôm nay · giá thấp nhất năm", promotion=sale, blocks=from_promotion(sale),
                                        status=Campaign.Status.SCHEDULED, send_at=tomorrow, created_by=self.staff)
            c.segments.add(seg_all)
            made += 1
        c = Campaign.objects.create(name="Thu cũ đổi mới: trợ giá đến 2 triệu", subject="{tên khách} ơi, máy cũ của bạn đáng giá hơn bạn nghĩ",
                                    blocks=blocks("Thu cũ đổi mới", "Trợ giá đến 2.000.000đ", "#1F2A44"), created_by=self.staff)
        c.segments.add(*[s for s in (seg_old, Segment.objects.filter(rule=Segment.Rule.RECENT_BUYERS).first()) if s])
        return made + 1
