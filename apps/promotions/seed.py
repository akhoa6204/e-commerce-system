"""Dữ liệu mẫu khuyến mãi (gọi từ lệnh seed_demo)."""
from datetime import timedelta

from django.utils import timezone

from apps.catalog.models import Category, Product

from .models import Promotion, PromotionPlacement


def _end_of_month():
    now = timezone.localtime()
    first_next = (now.replace(day=28) + timedelta(days=4)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return first_next - timedelta(minutes=1)


def seed_promotions():
    if Promotion.objects.exists():
        return 0
    now = timezone.now()
    eom = _end_of_month()
    cat = {c.slug: c for c in Category.objects.all()}
    prod = {p.slug: p for p in Product.objects.all()}
    data = [
        dict(slug="sale-12-12", name="Sale 12.12", kind="auto", tag="Sale 12.12", is_flash_sale=True, discount_type="percent",
             discount_value=12, max_discount=4_100_000, starts_at=now - timedelta(hours=2), ends_at=now + timedelta(hours=22),
             eyebrow="Sale 12.12 · chỉ hôm nay", title="Giá sốc trong 24 giờ", description="Giảm đến 12% cho điện thoại, tai nghe, đồng hồ.",
             perk_text="Sale 12.12: giảm thêm đến 12%", cta_label="Xem ngay", bg_color="#111111", illustration_kind="phone",
             products=["iphone-16", "sony-wh1000xm5", "apple-watch-se-44mm", "samsung-galaxy-s25", "jbl-flip-6", "ipad-air-m2-11-inch", "airpods-pro-2-usbc", "xiaomi-redmi-note-14"],
             slots=[("home_hero", 1), ("product", 1), ("promo_page", 1)]),
        dict(slug="uu-dai-hoc-sinh-sinh-vien", name="Ưu đãi học sinh, sinh viên", kind="info", audience="student", tag="Học sinh, sinh viên",
             discount_type="percent", discount_value=5, max_discount=2_000_000, ends_at=eom,
             eyebrow="Ưu đãi học sinh, sinh viên", title="Giảm thêm 5% khi mua laptop",
             description="Xác thực bằng thẻ sinh viên hoặc email trường tại cửa hàng. Áp dụng cùng giá khuyến mãi hiện có.",
             perk_text="Học sinh, sinh viên giảm thêm 5% (tối đa 2.000.000đ)", cta_label="Xem điều kiện", bg_color="#EDE7DD",
             illustration_kind="laptop", categories=["laptop", "may-tinh-bang"],
             slots=[("home_hero", 2), ("home_strip", 3), ("category", 1, "laptop"), ("product", 3), ("promo_page", 2)]),
        dict(slug="iphone-kem-airpods", name="Mua kèm iPhone + AirPods", kind="bundle", tag="Mua kèm", discount_type="amount",
             discount_value=500_000, eyebrow="Mua kèm tiết kiệm hơn", title="iPhone kèm AirPods giảm 500.000đ",
             description="Tự động giảm trong giỏ khi có iPhone 16 series và AirPods bất kỳ.", perk_text="Giảm 500.000đ khi mua kèm AirPods",
             cta_label="Xem sản phẩm áp dụng", bg_color="#E6E9ED", illustration_kind="headphone",
             products=["iphone-16", "iphone-16e", "iphone-16-pro-max"], bundle_products=["airpods-pro-2-usbc"],
             slots=[("home_hero", 3), ("category", 1, "dien-thoai"), ("product", 1), ("promo_page", 3)]),
        dict(slug="laptop-kem-chuot", name="Mua kèm chuột khi mua laptop", kind="bundle", tag="Mua kèm", discount_type="percent",
             discount_value=20, max_discount=600_000, eyebrow="Mua kèm phụ kiện", title="Giảm 20% chuột, bàn phím khi mua laptop",
             description="Tự động giảm trong giỏ hàng.", perk_text="Giảm 20% chuột, bàn phím khi mua kèm", cta_label="Xem phụ kiện",
             link_url="/phu-kien/", bg_color="#F3F2EF", illustration_kind="mouse", categories=["laptop"], bundle_products=["logitech-mx-master-3s"],
             slots=[("category", 2, "laptop"), ("product", 2), ("promo_page", 4)]),
        dict(slug="thu-cu-doi-moi", name="Thu cũ đổi mới", kind="info", tag="Thu cũ đổi mới", eyebrow="Thu cũ đổi mới",
             title="Trợ giá đến 2.000.000đ khi lên đời", description="Mang máy cũ đến cửa hàng để định giá. Áp dụng cho điện thoại, máy tính bảng.",
             perk_text="Trợ giá đến 2.000.000đ", cta_label="Ước tính giá máy cũ", link_url="/thu-cu-doi-moi/", bg_color="#E6EEE9", illustration_kind="phone",
             slots=[("home_strip", 1), ("promo_page", 5)]),
        dict(slug="tra-gop-0", name="Trả góp 0%", kind="info", eyebrow="Trả góp 0%", title="Trả góp 0% qua thẻ tín dụng",
             description="Kỳ hạn 6–12 tháng, duyệt nhanh tại cửa hàng.", perk_text="Kỳ hạn 6–12 tháng", bg_color="#F3F2EF",
             slots=[("home_strip", 2)]),
        dict(slug="giao-nhanh-2-gio", name="Giao nhanh 2 giờ", kind="info", eyebrow="Giao nhanh 2 giờ", title="Giao nhanh trong 2 giờ",
             description="Nội thành TP.HCM và Hà Nội.", perk_text="Nội thành TP.HCM, Hà Nội", bg_color="#F3F2EF", slots=[("home_strip", 4)]),
        dict(slug="pixel200", name="Mã PIXEL200", kind="coupon", code="PIXEL200", discount_type="amount", discount_value=200_000,
             min_order_value=5_000_000, ends_at=eom, title="Giảm 200.000đ", perk_text="Giảm 200.000đ cho đơn từ 5 triệu",
             slots=[("product", 2), ("promo_page", 1), ("cart", 1)]),
        dict(slug="pk10", name="Mã PK10", kind="coupon", code="PK10", discount_type="percent", discount_value=10, max_discount=300_000,
             min_order_value=990_000, categories=["phu-kien"], usage_limit=100, used_count=81, ends_at=now + timedelta(days=8),
             title="Giảm 10% phụ kiện", perk_text="Giảm 10% phụ kiện", slots=[("product", 2), ("promo_page", 2), ("cart", 2)]),
        dict(slug="lap500", name="Mã LAP500", kind="coupon", code="LAP500", discount_type="amount", discount_value=500_000,
             min_order_value=20_000_000, categories=["laptop"], per_user_limit=1, ends_at=eom, title="Giảm 500.000đ laptop",
             perk_text="Giảm 500.000đ cho laptop từ 20 triệu", slots=[("product", 2), ("promo_page", 3)]),
        dict(slug="chao-ban-moi", name="Quà chào mừng", kind="coupon", code="CHAOBAN", is_welcome=True, audience="first_order",
             discount_type="amount", discount_value=100_000, min_order_value=1_000_000, per_user_limit=1,
             title="Giảm 100.000đ cho đơn đầu tiên", perk_text="Khách mới giảm 100.000đ", slots=[]),
    ]
    for d in data:
        slots = d.pop("slots")
        m2m = {k: d.pop(k, []) for k in ("categories", "products", "bundle_products")}
        promo = Promotion.objects.create(**d)
        promo.categories.set([cat[s] for s in m2m["categories"] if s in cat])
        promo.products.set([prod[s] for s in m2m["products"] if s in prod])
        promo.bundle_products.set([prod[s] for s in m2m["bundle_products"] if s in prod])
        for slot in slots:
            PromotionPlacement.objects.create(promotion=promo, slot=slot[0], priority=slot[1],
                                              category=cat.get(slot[2]) if len(slot) > 2 else None)
    return len(data)


def seed_promotion_images(media_dir):
    """Gắn ảnh minh hoạ mẫu (seed/media/promotions/illustration-<slug>.png), giữ banner dạng chữ để vẫn sửa được nội dung."""
    from django.core.files import File

    n = 0
    for promo in Promotion.objects.filter(illustration=""):
        path = media_dir / "promotions" / f"illustration-{promo.slug}.png"
        if path.exists():
            with path.open("rb") as fh:
                promo.illustration.save(path.name, File(fh), save=False)
            if promo.slug == "thu-cu-doi-moi" and promo.bg_color.upper() == "#F3F2EF":
                promo.bg_color = "#E6EEE9"
            promo.save()
            n += 1
    return n
