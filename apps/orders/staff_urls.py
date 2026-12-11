from django.urls import path

from . import pos, staff_views as v

app_name = "staff_orders"

urlpatterns = [
    path("don-hang/", v.order_list, name="list"),
    path("don-hang/hang-loat/", v.bulk_action, name="bulk"),
    path("don-hang/xuat/", v.export, name="export"),
    path("don-hang/in/", v.print_slips, name="print"),
    path("don-hang/<str:code>/", v.order_detail, name="detail"),
    path("don-hang/<str:code>/thao-tac/", v.order_action, name="action"),
    path("ban-tai-quay/", pos.pos, name="pos"),
    path("ban-tai-quay/san-pham/", pos.product_search, name="pos_search"),
    path("ban-tai-quay/gio/", pos.cart_action, name="pos_cart"),
    path("ban-tai-quay/khach/", pos.customer_lookup, name="pos_customer"),
    path("ban-tai-quay/thanh-toan/", pos.checkout, name="pos_checkout"),
]
