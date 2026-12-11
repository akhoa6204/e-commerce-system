from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = "core"

urlpatterns = [
    path("", TemplateView.as_view(template_name="core/home_placeholder.html"), name="home"),
    path("styleguide/", views.StyleguideView.as_view(), name="styleguide"),
]
