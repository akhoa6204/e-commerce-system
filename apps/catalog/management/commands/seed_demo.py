"""python manage.py seed_demo  — tạo dữ liệu mẫu (danh mục, hãng, sản phẩm, biến thể, ảnh)."""
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import Brand, Category, Option, OptionColor, Product, ProductImage, ProductSpec, Tag
from apps.catalog.seed_data import BRANDS, CATEGORIES, PRODUCTS

SEED_MEDIA = Path(settings.BASE_DIR) / "seed" / "media"


class Command(BaseCommand):
    help = "Tạo dữ liệu mẫu cho cửa hàng. Chạy lại nhiều lần không tạo trùng."

    def add_arguments(self, parser):
        parser.add_argument("--no-images", action="store_true", help="Không tải ảnh mẫu (nhanh hơn khi dùng Cloudinary)")
        parser.add_argument("--no-promotions", action="store_true", help="Không tạo khuyến mãi và bài viết mẫu")

    def _image(self, product, rel, variant=None, order=0):
        path = SEED_MEDIA / rel
        if not path.exists():
            return 0
        with path.open("rb") as fh:
            img = ProductImage(product=product, variant=variant, order=order)
            img.image.save(path.name, File(fh), save=True)
        return 1

    def _attach_images(self, product, p):
        """Gắn ảnh sản phẩm và ảnh theo màu. Trả về số ảnh đã gắn."""
        n = 0
        for k, rel in enumerate(p.get("images", [])):
            n += self._image(product, rel, order=k)
        for oname, _specs, colors in p["options"]:
            for color, _hex, _price, _compare, _stock, imgs in colors:
                if not imgs:
                    continue
                variant = OptionColor.objects.filter(option__product=product, option__name=oname, color=color).first()
                for k, rel in enumerate(imgs):
                    n += self._image(product, rel, variant=variant, order=10 + k)
        return n

    def _backfill_images(self):
        """Sản phẩm mẫu tạo từ trước (chưa có ảnh) được gắn ảnh khi chạy lại lệnh."""
        n = 0
        for p in PRODUCTS:
            product = Product.objects.filter(code=p["code"]).first()
            if product and not product.images.exists():
                n += self._attach_images(product, p)
        return n

    def _fill_content(self):
        """Điền các trường còn trống (mô tả, mô tả SEO, thông số, mô tả danh mục/hãng) từ seed_content.

        Chỉ điền chỗ trống nên chạy lại nhiều lần không ghi đè nội dung đã sửa trong trang quản trị."""
        from apps.catalog.seed_content import BRAND_DESC, CATEGORY_DESC, PRODUCT_CONTENT

        norm = lambda s: s.replace("\u2011", "-").strip().lower()
        n = 0
        for slug, desc in CATEGORY_DESC.items():
            n += Category.objects.filter(slug=slug, description="").update(description=desc)
        for name, desc in BRAND_DESC.items():
            n += Brand.objects.filter(name=name, description="").update(description=desc)
        for code, c in PRODUCT_CONTENT.items():
            product = Product.objects.filter(code=code).select_related("category").first()
            if not product:
                continue
            changed = []
            if not product.meta_description and c.get("meta"):
                product.meta_description, changed = c["meta"][:160], changed + ["meta_description"]
            if not product.description and c.get("description"):
                product.description, changed = c["description"], changed + ["description"]
            if changed:
                product.save(update_fields=changed + ["updated_at"])
                n += 1
            # Nhóm của từng trường lấy theo mẫu thông số của danh mục
            groups = {norm(f["name"]): (g["group"], f["name"]) for g in product.category.spec_template for f in g["fields"]}
            have = {(norm(s.group), norm(s.name)) for s in product.specs.all()}
            for o in product.options.all():
                have |= {tuple(norm(x) for x in k.split("|", 1)) for k in o.specs if "|" in k}
            for i, (name, value) in enumerate(c.get("specs", {}).items()):
                group, field = groups.get(norm(name), (None, None))
                if group and (norm(group), norm(field)) not in have:
                    ProductSpec.objects.create(product=product, group=group, name=field, value=value)
                    have.add((norm(group), norm(field)))
                    n += 1
        return n

    @transaction.atomic
    def handle(self, *args, **opts):
        with_images = not opts["no_images"]
        cats = {}
        for i, c in enumerate(CATEGORIES):
            cat, _ = Category.objects.update_or_create(slug=c["slug"], defaults={
                "name": c["name"], "illustration": c["illustration"], "option_label": c["option_label"],
                "spec_template": c["spec_template"], "order": i})
            for j, t in enumerate(c["tags"]):
                Tag.objects.get_or_create(category=cat, name=t, defaults={"order": j})
            cats[c["slug"]] = cat
        brands = {}
        for i, (name, origin) in enumerate(BRANDS):
            brands[name], _ = Brand.objects.get_or_create(name=name, defaults={"origin": origin, "order": i})

        if with_images:  # logo hãng (SVG) cho dải logo trang chủ
            for brand in Brand.objects.filter(logo=""):
                path = SEED_MEDIA / "brands" / f"{brand.slug}.svg"
                if path.exists():
                    with path.open("rb") as fh:
                        brand.logo.save(path.name, File(fh), save=True)

        created = 0
        for p in PRODUCTS:
            if Product.objects.filter(code=p["code"]).exists():
                continue
            cat = cats[p["category"]]
            product = Product.objects.create(
                name=p["name"], code=p["code"], category=cat, brand=brands[p["brand"]],
                subtitle=p.get("subtitle", ""), description=p.get("description", ""), labels=p.get("labels", []),
                perks=p.get("perks", "Thu cũ đổi mới, trợ giá đến 2.000.000đ\nTrả góp 0% qua thẻ tín dụng"),
                warranty=p.get("warranty", "Bảo hành 12 tháng chính hãng"), is_featured=p.get("featured", False),
                sold_count=p.get("sold", 0), meta_title=f"{p['name']} chính hãng, trả góp 0%"[:60],
            )
            brands[p["brand"]].categories.add(cat)
            product.tags.set(Tag.objects.filter(category=cat, name__in=p.get("tags", [])))
            for group, fields in p.get("specs", {}).items():
                for name, value in fields.items():
                    ProductSpec.objects.create(product=product, group=group, name=name, value=value)
            first = True
            for oi, (oname, ospecs, colors) in enumerate(p["options"]):
                option = Option.objects.create(product=product, name=oname, specs=ospecs, order=oi)
                for ci, (color, hex_, price, compare, stock, imgs) in enumerate(colors):
                    variant = OptionColor.objects.create(
                        option=option, color=color, color_hex=hex_, price=price, compare_price=compare,
                        stock=stock, order=ci, is_default=first and stock > 0)
                    first = first and not variant.is_default
            if with_images:
                self._attach_images(product, p)
            created += 1
        n = self._fill_content()
        if opts["verbosity"] and n:
            self.stdout.write(self.style.SUCCESS(f"Đã bổ sung {n} mục nội dung mẫu (mô tả, SEO, thông số)."))
        if with_images:
            n = self._backfill_images()
            if opts["verbosity"] and n:
                self.stdout.write(self.style.SUCCESS(f"Đã gắn {n} ảnh cho sản phẩm mẫu tạo trước đó."))
        if opts["verbosity"]:
            self.stdout.write(self.style.SUCCESS(f"Đã tạo {created} sản phẩm mẫu ({Product.objects.count()} tổng)."))
        if not opts.get("no_promotions") and apps.is_installed("apps.promotions"):
            from apps.promotions.seed import seed_promotions

            n = seed_promotions()
            if opts["verbosity"] and n:
                self.stdout.write(self.style.SUCCESS(f"Đã tạo {n} chương trình khuyến mãi mẫu."))
            if with_images:
                from apps.promotions.seed import seed_promotion_images

                seed_promotion_images(SEED_MEDIA)
        if not opts.get("no_promotions") and apps.is_installed("apps.news"):
            from apps.news.seed import seed_news

            n = seed_news()
            if opts["verbosity"] and n:
                self.stdout.write(self.style.SUCCESS(f"Đã tạo {n} bài viết mẫu."))
            if with_images:
                from apps.news.seed import seed_news_images

                seed_news_images(SEED_MEDIA)
        if apps.is_installed("apps.tradein"):
            from apps.tradein.seed import seed_tradein

            n = seed_tradein()
            if opts["verbosity"] and n:
                self.stdout.write(self.style.SUCCESS(f"Đã tạo mẫu kiểm tra và {n} dòng giá thu cũ."))
