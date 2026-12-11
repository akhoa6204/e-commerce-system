"""Mẫu kiểm tra, bảng giá thu và trợ giá đổi mới (theo thiết kế màn quản trị Thu cũ đổi mới)."""
from apps.catalog.models import Brand, Category

from .models import CheckItem, CheckOption, DeviceType, TradeBonus, TradePrice

N, D, R = "none", "deduct", "reject"

PHONE_INFO = [{"key": "model", "label": "Dòng máy", "required": True}, {"key": "storage", "label": "Dung lượng", "required": True},
              {"key": "color", "label": "Màu"}, {"key": "imei", "label": "IMEI", "required": True},
              {"key": "origin", "label": "Nguồn gốc"}, {"key": "accessories", "label": "Phụ kiện kèm"}]
LAPTOP_INFO = [{"key": "model", "label": "Dòng máy", "required": True}, {"key": "cpu", "label": "CPU", "required": True},
               {"key": "year", "label": "Năm sản xuất"}, {"key": "ram", "label": "RAM", "required": True},
               {"key": "storage", "label": "Ổ cứng", "required": True}, {"key": "screen", "label": "Màn hình"},
               {"key": "serial", "label": "Service Tag / Serial", "required": True}, {"key": "accessories", "label": "Phụ kiện kèm"}]

# (tên, gợi ý, [(lựa chọn, cách tính, mức trừ, loại tối đa)])
PHONE_COMMON = [
    ("Tài khoản", "Đã thoát tài khoản trên máy", [("Đã thoát", N, 0, "A"), ("Chưa thoát", R, 0, "C")]),
    ("Màn hình", "", [("Như mới", N, 0, "A"), ("Xước nhẹ", D, 300_000, "A"), ("Xước nặng", D, 1_200_000, "B"), ("Ám, sọc, vỡ", R, 0, "C")]),
    ("Vỏ, viền", "", [("Như mới", N, 0, "A"), ("Cấn nhẹ", D, 400_000, "B"), ("Cấn móp nặng", D, 1_000_000, "C")]),
    ("Pin", "", [("Tốt", N, 0, "A"), ("Bình thường", D, 300_000, "B"), ("Yếu", D, 700_000, "C")]),
    ("Sinh trắc học, camera", "Vân tay / Face ID, camera trước sau", [("Hoạt động tốt", N, 0, "A"), ("Lỗi", D, 1_500_000, "C")]),
    ("Đã sửa chữa, thay linh kiện", "", [("Chưa", N, 0, "A"), ("Có", D, 500_000, "B")]),
]
APPLE_PHONE = [
    ("Tài khoản iCloud, Tìm iPhone", "", [("Đã thoát", N, 0, "A"), ("Chưa thoát", R, 0, "C")], "Tài khoản"),
    ("Pin (xem trong Cài đặt)", "Cài đặt › Pin › Tình trạng pin", [("Từ 90%", N, 0, "A"), ("80 – 89%", D, 500_000, "A"), ("Dưới 80%", D, 1_000_000, "C")], "Pin"),
]
SAMSUNG_PHONE = [
    ("Tài khoản Google (FRP)", "", [("Đã thoát", N, 0, "A"), ("Chưa thoát", R, 0, "C")], "Tài khoản"),
    ("Tài khoản Samsung, Find My Mobile", "", [("Đã thoát", N, 0, "A"), ("Chưa thoát", R, 0, "C")], None),
    ("Pin (ứng dụng Samsung Members)", "", [("Tốt", N, 0, "A"), ("Bình thường", D, 300_000, "B"), ("Yếu", D, 700_000, "C")], "Pin"),
    ("Bút S Pen", "Chỉ dòng Galaxy S Ultra, Note", [("Có, hoạt động", N, 0, "A"), ("Thiếu hoặc lỗi", D, 300_000, "A")], None),
]
TABLET_COMMON = PHONE_COMMON + [("Bút, bàn phím kèm", "", [("Có, hoạt động", N, 0, "A"), ("Không có", N, 0, "A"), ("Lỗi", D, 300_000, "A")])]
LAPTOP_COMMON = [
    ("Tài khoản, mật khẩu BIOS", "", [("Đã gỡ", N, 0, "A"), ("Còn khoá", R, 0, "C")]),
    ("Màn hình", "", [("Như mới", N, 0, "A"), ("Xước nhẹ", D, 300_000, "A"), ("Điểm chết, ám", D, 1_500_000, "C"), ("Vỡ, sọc", R, 0, "C")]),
    ("Vỏ, bản lề", "", [("Như mới", N, 0, "A"), ("Trầy, cấn nhẹ", D, 500_000, "B"), ("Lỏng, nứt", D, 1_200_000, "C")]),
    ("Bàn phím, touchpad", "", [("Tốt", N, 0, "A"), ("Lỗi vài phím", D, 500_000, "B"), ("Lỗi nặng", D, 1_500_000, "C")]),
    ("Pin (độ chai, số lần sạc)", "", [("Từ 85%", N, 0, "A"), ("70 – 84%", D, 700_000, "B"), ("Dưới 70%", D, 1_200_000, "C")]),
    ("Cổng, loa, webcam, wifi", "", [("Tốt", N, 0, "A"), ("Lỗi", D, 800_000, "C")]),
    ("Đã sửa chữa, nâng cấp", "", [("Chưa", N, 0, "A"), ("Có", N, 0, "B")]),
]

PRICES = [  # (loại, hãng, dòng máy, dung lượng, A, B, C)
    ("dien-thoai", "apple", "iPhone 15 Pro Max", "256GB", 19_800_000, 18_300_000, 15_900_000),
    ("dien-thoai", "apple", "iPhone 15", "128GB", 12_900_000, 11_800_000, 9_900_000),
    ("dien-thoai", "apple", "iPhone 14 Pro Max", "256GB", 14_500_000, 13_200_000, 11_000_000),
    ("dien-thoai", "apple", "iPhone 14 Pro Max", "128GB", 13_400_000, 12_200_000, 10_100_000),
    ("dien-thoai", "apple", "iPhone 13 Pro", "256GB", 10_600_000, 9_500_000, 7_900_000),
    ("dien-thoai", "apple", "iPhone 13", "128GB", 7_600_000, 6_800_000, 5_600_000),
    ("dien-thoai", "apple", "iPhone 12", "128GB", 5_400_000, 4_700_000, 4_100_000),
    ("dien-thoai", "samsung", "Galaxy S23 Ultra", "256GB", 12_900_000, 11_600_000, 9_400_000),
    ("dien-thoai", "samsung", "Galaxy S22 Ultra", "256GB", 8_600_000, 7_400_000, 6_100_000),
    ("dien-thoai", "samsung", "Galaxy A54", "128GB", 3_900_000, 3_300_000, 2_600_000),
    ("dien-thoai", "xiaomi", "Redmi Note 13", "128GB", 2_600_000, 2_200_000, 1_700_000),
    ("may-tinh-bang", "apple", "iPad Air 5 Wi‑Fi", "64GB", 6_300_000, 5_200_000, 4_300_000),
    ("may-tinh-bang", "apple", "iPad Gen 9 Wi‑Fi", "64GB", 3_900_000, 3_300_000, 2_700_000),
    ("may-tinh-bang", "samsung", "Galaxy Tab S8", "128GB", 6_800_000, 5_900_000, 4_800_000),
    ("laptop", "apple", "MacBook Air M1", "8GB/256GB", 9_800_000, 8_700_000, 7_200_000),
    ("laptop", "apple", "MacBook Air M2", "8GB/256GB", 14_200_000, 12_900_000, 10_800_000),
    ("laptop", "dell", "Dell XPS 13 9310", "i7/16GB/512GB", 11_500_000, 10_200_000, 8_400_000),
    ("laptop", "asus", "ASUS Vivobook 15", "i5/8GB/512GB", 6_200_000, 5_400_000, 4_300_000),
    ("laptop", "lenovo", "Lenovo ThinkPad T14", "i5/16GB/512GB", 8_400_000, 7_400_000, 6_000_000),
]

BONUSES = [("Điện thoại mới từ 20 triệu", "dien-thoai", 20_000_000, 2_000_000), ("Điện thoại mới dưới 20 triệu", "dien-thoai", 0, 1_000_000),
           ("Laptop mới", "laptop", 0, 1_500_000), ("Máy tính bảng mới", "may-tinh-bang", 0, 500_000)]


def _items(dtype, spec, brand=None, common=None):
    for i, row in enumerate(spec):
        name, hint, options = row[:3]
        replaces = common.get(row[3]) if brand and len(row) > 3 and row[3] else None
        item = CheckItem.objects.create(device_type=dtype, brand=brand, replaces=replaces, name=name, hint=hint,
                                        order=(replaces.order if replaces else 50 + i))
        for k, (label, action, amount, grade) in enumerate(options):
            CheckOption.objects.create(item=item, label=label, action=action, amount=amount, grade=grade, order=k)
        if not brand:
            common[name] = item


def seed_tradein():
    if DeviceType.objects.exists():
        return 0
    cat = {c.slug: c for c in Category.objects.all()}
    brand = {b.slug: b for b in Brand.objects.all()}
    types = {
        "dien-thoai": DeviceType.objects.create(name="Điện thoại", slug="dien-thoai", category=cat.get("dien-thoai"), illustration="phone", info_fields=PHONE_INFO, order=1),
        "may-tinh-bang": DeviceType.objects.create(name="Máy tính bảng", slug="may-tinh-bang", category=cat.get("may-tinh-bang"), illustration="tablet", info_fields=PHONE_INFO, order=2),
        "laptop": DeviceType.objects.create(name="Laptop", slug="laptop", category=cat.get("laptop"), illustration="laptop", info_fields=LAPTOP_INFO, order=3),
    }
    for key, spec in (("dien-thoai", PHONE_COMMON), ("may-tinh-bang", TABLET_COMMON), ("laptop", LAPTOP_COMMON)):
        common = {}
        _items(types[key], spec, common=common)
        if key != "laptop":
            _items(types[key], APPLE_PHONE, brand["apple"], common)
            _items(types[key], SAMSUNG_PHONE if key == "dien-thoai" else SAMSUNG_PHONE[:1], brand["samsung"], common)
    for t, b, model, variant, a, bb, c in PRICES:
        TradePrice.objects.create(device_type=types[t], brand=brand[b], model_name=model, variant=variant, price_a=a, price_b=bb, price_c=c)
    for label, c, min_price, amount in BONUSES:
        if c in cat:
            TradeBonus.objects.create(label=label, category=cat[c], min_price=min_price, amount=amount)
    return len(PRICES)
