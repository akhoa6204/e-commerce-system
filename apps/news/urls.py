from django.urls import path

from . import views

app_name = "news"

urlpatterns = [
    path("tin-tuc/", views.index, name="index"),
    path("tin-tuc/<slug:slug>/", views.detail, name="detail"),
]
