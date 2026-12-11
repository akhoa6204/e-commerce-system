from django.urls import path

from . import views

app_name = "cart"

urlpatterns = [
    path("", views.detail, name="detail"),
    path("them/", views.add, name="add"),
    path("<int:pk>/cap-nhat/", views.update, name="update"),
    path("<int:pk>/chon/", views.toggle, name="toggle"),
    path("chon-tat-ca/", views.toggle_all, name="toggle_all"),
    path("<int:pk>/xoa/", views.remove, name="remove"),
    path("ma-giam-gia/", views.apply_coupon, name="coupon"),
]
