from django.urls import path

from . import views

app_name = "reviews"

urlpatterns = [
    path("tai-khoan/danh-gia/", views.my_reviews, name="mine"),
    path("tai-khoan/danh-gia/don/<str:code>/", views.order_review, name="order"),
    path("tai-khoan/danh-gia/<int:pk>/sua/", views.edit_review, name="edit"),
    path("danh-gia/san-pham/<int:product_id>/", views.product_reviews, name="product"),
]
