from django.urls import path

from apps.catalog.views import home

from . import views

app_name = "core"

urlpatterns = [
    path("", home, name="home"),
    path("styleguide/", views.StyleguideView.as_view(), name="styleguide"),
]
