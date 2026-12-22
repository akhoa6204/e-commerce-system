"""Hiểu câu khách gõ: bỏ dấu, tách khoảng giá và danh mục, còn lại là từ khoá."""
import re
import unicodedata
from dataclasses import dataclass, field

CATEGORY_WORDS = [  # (cụm từ, slug danh mục), cụm dài đứng trước
    ("may tinh bang", "may-tinh-bang"), ("tablet", "may-tinh-bang"),
    ("may tinh xach tay", "laptop"), ("laptop", "laptop"), ("may tinh", "laptop"),
    ("dien thoai", "dien-thoai"), ("smartphone", "dien-thoai"), ("dt", "dien-thoai"),
    ("phu kien", "phu-kien"), ("may cu", "may-cu"),
]
SYNONYMS = {"ip": "iphone", "ss": "samsung", "sam": "samsung", "mac": "macbook", "nb": "laptop"}
JOINS = [("sam sung", "samsung"), ("mac book", "macbook"), ("air pods", "airpods"), ("i phone", "iphone"), ("red mi", "redmi")]
STOP_WORDS = set("cho cua va hoac voi co la thi nguoi toi minh em anh chi can mua tim muon loai cai chiec may nao gi de "
                 "lam khoang tam duoc nhung mot trong o ban hang san pham".split())

_NUM = r"(\d+(?:[.,]\d+)?)"
_UNIT = r"\s*(trieu|tr|m|cu|nghin|ngan|k)\b"
_RANGE = re.compile(rf"(?:gia\s+)?(?:tu\s+)?{_NUM}(?:{_UNIT})?\s*(?:-|–|den|toi)\s*{_NUM}{_UNIT}")
_MAX = re.compile(rf"(?:gia\s+)?(?:duoi|toi da|khong qua|nho hon|re hon|<)\s*{_NUM}{_UNIT}")
_MIN = re.compile(rf"(?:gia\s+)?(?:tren|tu|hon|lon hon|toi thieu|>)\s*{_NUM}{_UNIT}")
_ABOUT = re.compile(rf"(?:gia\s+)?(?:khoang|tam|co|gan)?\s*(?!\d\s*k\b){_NUM}{_UNIT}")  # "2k", "4k" là độ phân giải


def fold(text):
    """Chữ thường, không dấu: 'Điện Thoại' -> 'dien thoai'."""
    text = unicodedata.normalize("NFKD", (text or "").lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))


def clean(text):
    """fold rồi bỏ ký tự lạ: 'WH-1000XM5' -> 'wh 1000xm5'."""
    return re.sub(r"[^a-z0-9]+", " ", fold(text)).strip()


def _money(number, unit):
    factor = 1_000 if unit in {"nghin", "ngan", "k"} else 1_000_000
    return int(float(number.replace(",", ".")) * factor)


@dataclass
class ParsedQuery:
    text: str  # câu gõ đã bỏ phần giá, còn dấu: đưa vào model
    words: list = field(default_factory=list)
    category: str = ""
    price_min: int | None = None
    price_max: int | None = None


def _parse_price(folded, parsed):
    """Trả về vị trí đoạn nói về giá, hoặc None."""
    if m := _RANGE.search(folded):
        parsed.price_min = _money(m[1], m[2] or m[4])
        parsed.price_max = _money(m[3], m[4])
        if parsed.price_min > parsed.price_max:
            parsed.price_min, parsed.price_max = parsed.price_max, parsed.price_min
    elif m := _MAX.search(folded):
        parsed.price_max = _money(m[1], m[2])
    elif m := _MIN.search(folded):
        parsed.price_min = _money(m[1], m[2])
    elif m := _ABOUT.search(folded):
        value = _money(m[1], m[2])
        parsed.price_min, parsed.price_max = value * 85 // 100, value * 115 // 100
    return m.span() if m else None


def parse(q, skip=(), detect_category=True):
    """skip: các điều kiện khách đã bấm bỏ ("gia", "danh-muc"), khi đó phần chữ tương ứng cũng bị bỏ qua."""
    q = unicodedata.normalize("NFC", " ".join((q or "").split()))[:200]
    parsed = ParsedQuery(text=q)
    folded = fold(q)
    if span := _parse_price(folded, parsed):
        # fold giữ nguyên độ dài với chữ Việt dựng sẵn nên dùng chung vị trí được; lệch thì để model đọc cả câu.
        if len(folded) == len(q):
            parsed.text = " ".join((q[:span[0]] + " " + q[span[1]:]).split())
        folded = folded[:span[0]] + " " + folded[span[1]:]
        if "gia" in skip:
            parsed.price_min = parsed.price_max = None
    folded = clean(folded)
    folded = re.sub(r"\b([a-z]{2,})(\d)", r"\1 \2", folded)  # iphone15 -> iphone 15
    folded = re.sub(r"\b(\d+) (gb|tb|hz|inch|w)\b", r"\1\2", folded)  # 256 gb -> 256gb
    folded = f" {' '.join(folded.split())} "
    for a, b in JOINS:
        folded = folded.replace(f" {a} ", f" {b} ")
    if detect_category:
        for phrase, slug in CATEGORY_WORDS:
            if f" cho {phrase} " in folded:  # "củ sạc cho laptop": tìm củ sạc chứ không phải laptop
                break
            if f" {phrase} " in folded:
                parsed.category = "" if "danh-muc" in skip else slug
                folded = folded.replace(f" {phrase} ", " ")
                break
    words = [SYNONYMS.get(w, w) for w in folded.split()]
    parsed.words = list(dict.fromkeys(w for w in words if w not in STOP_WORDS))
    return parsed
