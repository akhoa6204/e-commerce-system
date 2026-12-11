from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("sepay/webhook/", views.sepay_webhook, name="sepay_webhook"),
]
