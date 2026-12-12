from django.urls import path

from . import views

app_name = "marketing"

urlpatterns = [
    path("email/o/<uuid:token>/", views.open_pixel, name="open"),
    path("email/c/<uuid:token>/", views.click, name="click"),
    path("email/huy-nhan/<uuid:token>/", views.unsubscribe, name="unsubscribe"),
]
