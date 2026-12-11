from django.urls import path

from . import staff_views as v

app_name = "staff_catalog"

urlpatterns = [
    path("san-pham/", v.product_list, name="products"),
    path("san-pham/hang-loat/", v.product_bulk, name="product_bulk"),
    path("san-pham/them/", v.product_edit, name="product_new"),
    path("san-pham/thong-so/", v.product_category_fields, name="product_category_fields"),
    path("san-pham/xuat/", v.product_export, name="product_export"),
    path("san-pham/nhap/", v.product_import, name="product_import"),
    path("san-pham/<int:pk>/", v.product_edit, name="product_edit"),
    path("san-pham/<int:pk>/xoa/", v.product_delete, name="product_delete"),
    path("danh-muc/", v.category_edit, name="categories"),
    path("danh-muc/them/", v.category_edit, name="category_new"),
    path("danh-muc/sap-xep/", v.category_reorder, name="category_reorder"),
    path("danh-muc/<int:pk>/", v.category_edit, name="category_edit"),
    path("danh-muc/<int:pk>/xoa/", v.category_delete, name="category_delete"),
    path("hang/", v.brand_list, name="brands"),
    path("hang/<int:pk>/xoa/", v.brand_delete, name="brand_delete"),
]
