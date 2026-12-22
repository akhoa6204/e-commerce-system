"""Bộ lọc trang danh mục/tìm kiếm: hãng, khoảng giá, nhu cầu, thông số; sắp xếp."""
from dataclasses import dataclass, field

from django.db.models import Count, F, Q

from apps.core.utils import format_vnd

from .models import Brand, ProductSpec

PRICE_BUCKETS = [
    ("duoi-15", "Dưới 15 triệu", None, 15_000_000),
    ("15-25", "15 – 25 triệu", 15_000_000, 25_000_000),
    ("25-35", "25 – 35 triệu", 25_000_000, 35_000_000),
    ("tren-35", "Trên 35 triệu", 35_000_000, None),
]
SORTS = [
    ("noi-bat", "Nổi bật", ["-is_featured", "-sold_count"]),
    ("ban-chay", "Bán chạy", ["-sold_count"]),
    ("gia-tang", "Giá thấp đến cao", ["min_price"]),
    ("gia-giam", "Giá cao đến thấp", [F("min_price").desc(nulls_last=True)]),
    ("moi-nhat", "Mới nhất", ["-created_at"]),
]

RELEVANCE = ("phu-hop", "Phù hợp nhất")  # chỉ có khi khách đang tìm kiếm


def _int(value):
    try:
        return int(str(value).replace(".", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


@dataclass
class ListingFilter:
    params: object  # request.GET
    category: object = None
    active: list = field(default_factory=list)  # [(label, url_without_it)]
    found: object = None  # SearchResult của ô tìm kiếm, nếu có

    def apply(self, qs):
        g = self.params
        brands = g.getlist("hang")
        if brands:
            qs = qs.filter(brand__slug__in=brands)
        tags = g.getlist("nhu-cau")
        if tags and self.category:
            qs = qs.filter(tags__slug__in=tags, tags__category=self.category)
        price_q = Q()
        for key in g.getlist("gia"):
            for k, _, lo, hi in PRICE_BUCKETS:
                if k == key:
                    cond = Q()
                    if lo is not None:
                        cond &= Q(min_price__gte=lo)
                    if hi is not None:
                        cond &= Q(min_price__lt=hi)
                    price_q |= cond
        if price_q:
            qs = qs.filter(price_q)
        lo, hi = _int(g.get("gia-tu")), _int(g.get("gia-den"))
        if lo:
            qs = qs.filter(min_price__gte=lo)
        if hi:
            qs = qs.filter(min_price__lte=hi)
        for i, (group, name) in enumerate(self.spec_fields()):
            values = g.getlist(f"ts{i}")
            if values:
                qs = qs.filter(Q(specs__group=group, specs__name=name, specs__value__in=values)
                               | Q(**{f"options__specs__{group}|{name}__in": values}))
        sort = dict((k, o) for k, _, o in SORTS).get(self.sort, [])
        if self.sort == RELEVANCE[0]:
            qs, sort = qs.annotate(relevance=self.found.order()), ["relevance"]
        return qs.distinct().order_by(*sort, "-id")

    def sorts(self):
        return ([RELEVANCE] if self.found else []) + [(k, label) for k, label, _ in SORTS]

    @property
    def sort(self):
        keys = [k for k, _ in self.sorts()]
        chosen = self.params.get("sap-xep")
        return chosen if chosen in keys else keys[0]

    def spec_fields(self):
        return self.category.filter_fields if self.category else []

    # ---- Dữ liệu cho sidebar ----
    def brand_options(self, base_qs):
        selected = set(self.params.getlist("hang"))
        counts = dict(base_qs.order_by().values_list("brand__slug").annotate(n=Count("id", distinct=True)))
        brands = Brand.objects.filter(slug__in=counts.keys(), is_active=True)
        return [{"value": b.slug, "label": b.name, "count": counts[b.slug], "checked": b.slug in selected, "logo": b.logo} for b in brands]

    def quick_options(self, param, items):
        """Nút lọc nhanh đầu trang danh mục. url: bấm vào thì thêm hoặc bỏ mục đó, giữ các bộ lọc khác."""
        chosen = self.params.getlist(param)
        return [{"item": i, "checked": i.slug in chosen,
                 "url": self.url_with(param, [v for v in chosen if v != i.slug] if i.slug in chosen else [*chosen, i.slug])}
                for i in items]

    def url_with(self, param, values):
        p = self.params.copy()
        p.setlist(param, values)
        p.pop("page", None)
        return "?" + p.urlencode()

    def price_options(self, base_qs):
        selected = set(self.params.getlist("gia"))
        result = []
        for key, label, lo, hi in PRICE_BUCKETS:
            qs = base_qs
            if lo is not None:
                qs = qs.filter(min_price__gte=lo)
            if hi is not None:
                qs = qs.filter(min_price__lt=hi)
            result.append({"value": key, "label": label, "count": qs.count(), "checked": key in selected})
        return result

    def tag_options(self, base_qs):
        if not self.category:
            return []
        selected = set(self.params.getlist("nhu-cau"))
        return [{"value": t.slug, "label": t.name, "count": t.n, "checked": t.slug in selected}
                for t in self.category.tags.annotate(n=Count("products", filter=Q(products__in=base_qs), distinct=True))]

    def spec_options(self, base_qs):
        groups = []
        product_ids = list(base_qs.values_list("id", flat=True))
        for i, (group, name) in enumerate(self.spec_fields()):
            selected = set(self.params.getlist(f"ts{i}"))
            values = set(ProductSpec.objects.filter(product_id__in=product_ids, group=group, name=name)
                         .exclude(value="").values_list("value", flat=True))
            from .models import Option
            for specs in Option.objects.filter(product_id__in=product_ids, is_active=True).values_list("specs", flat=True):
                v = (specs or {}).get(f"{group}|{name}")
                if v:
                    values.add(v)
            if values:
                groups.append({"param": f"ts{i}", "label": name,
                               "values": [{"value": v, "checked": v in selected} for v in sorted(values, key=_natural)]})
        return groups

    def chips(self, brand_opts, price_opts, tag_opts, spec_opts):
        """Danh sách bộ lọc đang chọn, mỗi cái kèm URL để bỏ nó."""
        chips = []
        for key, label in self.found.conditions if self.found else []:  # điều kiện tự hiểu từ câu gõ
            p = self.params.copy()
            p.appendlist("bo", key)
            p.pop("page", None)
            chips.append((label, "?" + p.urlencode()))
        def without(param, value):
            p = self.params.copy()
            p.setlist(param, [v for v in p.getlist(param) if v != value])
            p.pop("page", None)
            return "?" + p.urlencode()
        for o in brand_opts:
            if o["checked"]:
                chips.append((o["label"], without("hang", o["value"])))
        for o in price_opts:
            if o["checked"]:
                chips.append((o["label"], without("gia", o["value"])))
        for o in tag_opts:
            if o["checked"]:
                chips.append((o["label"], without("nhu-cau", o["value"])))
        for g in spec_opts:
            for v in g["values"]:
                if v["checked"]:
                    chips.append((f"{g['label']} {v['value']}", without(g["param"], v["value"])))
        for key, label in (("gia-tu", "Từ"), ("gia-den", "Đến")):
            if _int(self.params.get(key)):
                p = self.params.copy(); p.pop(key); p.pop("page", None)
                chips.append((f"{label} {format_vnd(_int(self.params.get(key)))}", "?" + p.urlencode()))
        return chips


def _natural(value):
    import re
    m = re.match(r"([\d.]+)\s*(TB|GB)?", value)
    if m:
        try:
            n = float(m.group(1))
            return (0, n * (1024 if m.group(2) == "TB" else 1), value)
        except ValueError:
            pass
    return (1, 0, value)
