from django.urls import path

from . import staff_views as v

app_name = "staff_reviews"

urlpatterns = [
    path("danh-gia/", v.review_list, name="list"),
    path("danh-gia/<int:pk>/", v.review_action, name="action"),
]
