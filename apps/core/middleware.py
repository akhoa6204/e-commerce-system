from django.shortcuts import render

# Đường dẫn vẫn mở khi bảo trì: khu quản trị, đăng nhập, webhook thanh toán, tệp tĩnh.
OPEN_PATHS = ("/quan-tri/", "/django-admin/", "/tai-khoan/dang-nhap/", "/tai-khoan/dang-xuat/", "/thanh-toan/sepay/webhook/",
              "/static/", "/media/", "/favicon.ico")


class MaintenanceMiddleware:
    """Bật “Chế độ bảo trì” trong Cài đặt cửa hàng: khách thấy trang bảo trì, nhân viên vẫn dùng bình thường."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith(OPEN_PATHS) and not getattr(request.user, "is_staff", False):
            from .models import store

            s = store()
            if s.maintenance:
                return render(request, "core/maintenance.html", {"store": s}, status=503)
        return self.get_response(request)
