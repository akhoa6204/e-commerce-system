"""python manage.py evaluate_search: đo tìm kiếm trên bộ câu hỏi mẫu (dữ liệu của seed_demo).

Mỗi câu kèm mã các sản phẩm được coi là đúng. Đạt khi có ít nhất một sản phẩm đúng trong 5 kết quả đầu;
độ chính xác là tỉ lệ sản phẩm đúng trong 5 kết quả đầu. Câu có danh sách rỗng phải không ra kết quả nào.
"""
from unittest.mock import patch

from django.core.management.base import BaseCommand

from apps.catalog.models import Product
from apps.recommendations.search import search

PHONES = "XRN14 SSA15 SSS25 SSZF6 IP13 IP15P IP15 IP16E IP16 IP16PM"
QUERIES = {
    "Tên máy": {
        "iphone 15": "IP15 IP15P", "ip 16 pro max": "IP16PM", "iphone16e": "IP16E", "ihpone 13": "IP13",
        "samsung a15": "SSA15", "samsumg s25": "SSS25", "galaxy z fold": "SSZF6", "redmi note 14": "XRN14",
        "macbok air m3": "MBA13M3", "legion 5": "LNLG516", "asus vivobook": "ASVB15", "msi katana": "MSIKT15",
        "ipad air": "IPADAM2", "air pods pro": "APP2C", "sony xm5": "SNXM5", "mx master 3s": "LGMX3S",
    },
    "Bộ lọc": {
        "dien thoai": PHONES, "laptop dưới 20 triệu": "ASVB15", "điện thoại dưới 5 triệu": "XRN14 SSA15",
        "laptop gaming": "MSIKT15 LNLG516", "máy tính bảng dưới 10 triệu": "SSTS9FE",
        "điện thoại samsung trên 20 triệu": "SSS25 SSZF6",
    },
    "Nhu cầu": {
        "máy pin trâu cho người lớn tuổi": "XRN14 SSA15 IP15P", "điện thoại chụp ảnh đẹp": "IP16PM IP16 SSS25 SSZF6",
        "máy chơi game nặng": "MSIKT15 LNLG516 IP16PM SSS25", "tai nghe đi máy bay": "SNXM5 APP2C",
        "tai nghe để tập gym": "APP2C", "loa nghe nhạc ngoài trời": "JBLF6", "loa mang đi biển": "JBLF6",
        "máy tính cho sinh viên": "ASVB15 DLI14 ASZB14 MBA13M3", "laptop nhẹ mang đi làm": "ASZB14 MBA13M3",
        "thiết bị để vẽ": "IPADAM2 SSTS9FE", "màn hình làm đồ họa": "LG27QN DLU24", "đồng hồ đo nhịp tim": "AWSE44",
        "củ sạc cho laptop": "ANKGAN65", "chuột không dây cho văn phòng": "LGMX3S",
        "điện thoại gập được": "SSZF6", "điện thoại rẻ cho học sinh": "XRN14 SSA15 IP13",
    },
    "Cửa hàng không bán": {"tủ lạnh": "", "nồi cơm điện": "", "tivi": "", "áo thun": ""},
}


class Command(BaseCommand):
    help = "Đo chất lượng tìm kiếm trên bộ câu hỏi mẫu"

    def handle(self, *args, **opts):
        codes = dict(Product.objects.values_list("pk", "code"))
        for group, queries in QUERIES.items():
            self.stdout.write(self.style.MIGRATE_HEADING(group))
            totals = {"chỉ từ khoá": [0, 0.0], "kết hợp": [0, 0.0]}
            for q, expected in queries.items():
                expected = set(expected.split())
                for name, total in totals.items():
                    if name == "kết hợp":
                        result = search(Product.objects.visible().with_price(), q)
                    else:
                        with patch("apps.recommendations.search._vector_ids", return_value=[]):
                            result = search(Product.objects.visible().with_price(), q)
                    top = [codes[pk] for pk in result.ids[:5]]
                    right = sum(c in expected for c in top)
                    ok = bool(right) if expected else not top
                    total[0] += ok
                    total[1] += right / len(top) if top else float(not expected)
                    if opts["verbosity"] > 1 or name == "kết hợp" and not ok:
                        self.stdout.write(f"  {'đạt' if ok else 'TRƯỢT'} [{name}] {q}: {' '.join(top) or 'không có'}")
            for name, (hits, precision) in totals.items():
                self.stdout.write(f"  {name}: đạt {hits}/{len(queries)}, độ chính xác {precision / len(queries):.0%}")
