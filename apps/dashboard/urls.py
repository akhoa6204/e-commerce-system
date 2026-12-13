from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="index"),
    path("tim-kiem/", views.staff_search, name="search"),
    path("cai-dat/", views.store_settings, name="settings"),
]
