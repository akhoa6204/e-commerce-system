from django.urls import path

from . import staff_views as v

app_name = "staff_promotions"

urlpatterns = [
    path("khuyen-mai/", v.promo_list, name="list"),
    path("khuyen-mai/them/", v.promo_edit, name="new"),
    path("khuyen-mai/xem-truoc/", v.promo_preview, name="preview_new"),
    path("khuyen-mai/<int:pk>/", v.promo_edit, name="edit"),
    path("khuyen-mai/<int:pk>/xem-truoc/", v.promo_preview, name="preview"),
    path("khuyen-mai/<int:pk>/tam-dung/", v.promo_toggle, name="toggle"),
    path("khuyen-mai/<int:pk>/xoa/", v.promo_delete, name="delete"),
]
