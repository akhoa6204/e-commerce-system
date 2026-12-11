from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    # Thanh toán
    path("dat-hang/", views.checkout, name="checkout"),
    path("dat-hang/<str:code>/", views.placed, name="placed"),
    path("dat-hang/<str:code>/trang-thai/", views.payment_status, name="payment_status"),
    # Đơn hàng của tôi
    path("tai-khoan/don-hang/", views.my_orders, name="list"),
    path("tai-khoan/don-hang/<str:code>/", views.order_detail, name="detail"),
    path("tai-khoan/don-hang/<str:code>/huy/", views.cancel, name="cancel"),
    path("tai-khoan/don-hang/<str:code>/mua-lai/", views.reorder, name="reorder"),
]
