from django.urls import path

from . import staff_views as v

app_name = "staff_news"

urlpatterns = [
    path("tin-tuc/", v.post_list, name="list"),
    path("tin-tuc/viet-bai/", v.post_edit, name="new"),
    path("tin-tuc/<int:pk>/", v.post_edit, name="edit"),
    path("tin-tuc/<int:pk>/thao-tac/", v.post_action, name="action"),
    path("tin-tuc/chuyen-muc/them/", v.category_save, name="category_new"),
    path("tin-tuc/chuyen-muc/<int:pk>/", v.category_save, name="category_edit"),
    path("tin-tuc/chuyen-muc/sap-xep/", v.category_reorder, name="category_reorder"),
    path("tin-tuc/cai-dat/", v.settings_save, name="settings"),
]
