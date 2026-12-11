from django.urls import path

from apps.catalog.views import home

from . import views

app_name = "core"

urlpatterns = [
    path("", home, name="home"),
    path("quan-tri/tai-anh/", views.upload_image, name="upload_image"),
    path("styleguide/", views.StyleguideView.as_view(), name="styleguide"),
]
