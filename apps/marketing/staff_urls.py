from django.urls import path

from . import staff_views as v

app_name = "staff_marketing"

urlpatterns = [
    path("email/", v.campaign_list, name="list"),
    path("email/them/", v.campaign_edit, name="new"),
    path("email/<int:pk>/", v.campaign_edit, name="edit"),
    path("email/<int:pk>/thao-tac/", v.campaign_action, name="action"),
    path("email/<int:pk>/dung/", v.builder, name="builder"),
    path("email/<int:pk>/dung/xem/", v.builder_render, name="builder_render"),
    path("email/<int:pk>/xem-truoc/", v.preview, name="preview"),
    path("email/nhom/", v.segment_save, name="segment_save"),
    path("email/tu-dong/<slug:key>/", v.automatic_preview, name="auto_preview"),
]
