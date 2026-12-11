from django.urls import path

from . import views

app_name = "catalog"

# Đặt cuối cùng trong config/urls.py vì <slug>/ bắt mọi đường dẫn một cấp.
urlpatterns = [
    path("tim-kiem/", views.search, name="search"),
    path("<slug:slug>/", views.category_detail, name="category"),
    path("<slug:category_slug>/<slug:slug>/", views.product_detail, name="product"),
]
