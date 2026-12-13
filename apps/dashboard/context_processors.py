def staff_badges(request):
    """Số đếm cạnh menu quản trị và danh sách menu (chỉ tính khi vào khu quản trị)."""
    if not request.path.startswith("/quan-tri/") or not getattr(request, "user", None) or not request.user.is_staff:
        return {}
    from .services import badge_counts

    badges = badge_counts()
    return {"staff_badges": badges, "staff_menu": staff_menu(request.path, badges)}


# (nhóm, [(nhãn, đường dẫn, icon, khoá số đếm, so khớp tuyệt đối)])
MENU = [
    ("", [("Tổng quan", "/quan-tri/", "chart", "", True)]),
    ("Bán hàng", [
        ("Đơn hàng", "/quan-tri/don-hang/", "receipt", "orders", False),
        ("Tạo đơn tại quầy", "/quan-tri/ban-tai-quay/", "store", "", False),
        ("Thu cũ đổi mới", "/quan-tri/thu-cu/phieu/", "swap", "tradeins", False),
        ("Khách hàng", "/quan-tri/khach-hang/", "users", "", False),
    ]),
    ("Marketing", [
        ("Khuyến mãi", "/quan-tri/khuyen-mai/", "percent", "", False),
        ("Tin tức", "/quan-tri/tin-tuc/", "news", "", False),
        ("Email", "/quan-tri/email/", "mail", "", False),
    ]),
    ("Sản phẩm", [
        ("Tất cả sản phẩm", "/quan-tri/san-pham/", "box", "", False),
        ("Danh mục", "/quan-tri/danh-muc/", "grid", "", False),
        ("Hãng", "/quan-tri/hang/", "tag", "", False),
        ("Bảng giá thu cũ", "/quan-tri/thu-cu/bang-gia/", "cash", "", False),
        ("Mẫu kiểm tra máy", "/quan-tri/thu-cu/mau-kiem-tra/", "check-circle", "", False),
    ]),
    ("Chăm sóc", [("Đánh giá", "/quan-tri/danh-gia/", "star", "reviews", False)]),
    ("Hệ thống", [("Cài đặt cửa hàng", "/quan-tri/cai-dat/", "settings", "", False)]),
]


def staff_menu(path, badges):
    out = []
    for group, items in MENU:
        rows = []
        for label, href, icon, badge, exact in items:
            active = path == href if exact else path.startswith(href)
            rows.append({"label": label, "href": href, "icon": icon, "badge": badges.get(badge) if badge else 0, "active": active})
        out.append({"group": group, "items": rows})
    return out
