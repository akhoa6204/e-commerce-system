from django.urls import path

from . import staff_views as v

app_name = "staff_accounts"

urlpatterns = [
    path("khach-hang/", v.customer_list, name="customers"),
    path("khach-hang/<int:pk>/", v.customer_detail, name="customer"),
    path("khach-hang/<int:pk>/thao-tac/", v.customer_action, name="customer_action"),
]
