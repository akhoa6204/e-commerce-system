from django.urls import path

from . import views

app_name = "promotions"

urlpatterns = [
    path("khuyen-mai/", views.index, name="index"),
    path("khuyen-mai/<slug:slug>/", views.detail, name="detail"),
    path("khuyen-mai/<slug:slug>/luu-ma/", views.save_coupon, name="save"),
]
