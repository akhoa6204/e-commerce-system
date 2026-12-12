from django.urls import path

from . import staff_views as v

app_name = "staff_tradein"

urlpatterns = [
    path("thu-cu/phieu/", v.slip_list, name="list"),
    path("thu-cu/phieu/them/", v.slip_edit, name="new"),
    path("thu-cu/phieu/<str:code>/", v.slip_edit, name="slip"),
    path("thu-cu/phieu/<str:code>/in/", v.slip_print, name="print"),
    path("thu-cu/bang-gia/", v.price_list, name="prices"),
    path("thu-cu/bang-gia/nhap/", v.price_import, name="price_import"),
    path("thu-cu/mau-kiem-tra/", v.checks, name="checks"),
    path("thu-cu/loai-may/", v.device_type_save, name="device_type"),
]
