from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.templatetags.static import static as static_url
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("favicon.ico", RedirectView.as_view(url=static_url("img/favicon/favicon.ico"), permanent=True)),
    path("django-admin/", admin.site.urls),
    path("quan-tri/", include("apps.dashboard.urls")),
    path("quan-tri/", include("apps.orders.staff_urls")),
    path("quan-tri/", include("apps.catalog.staff_urls")),
    path("quan-tri/", include("apps.promotions.staff_urls")),
    path("quan-tri/", include("apps.news.staff_urls")),
    path("quan-tri/", include("apps.tradein.staff_urls")),
    path("quan-tri/", include("apps.reviews.staff_urls")),
    path("quan-tri/", include("apps.accounts.staff_urls")),
    path("quan-tri/", include("apps.marketing.staff_urls")),
    path("", include("apps.marketing.urls")),
    path("", include("apps.reviews.urls")),
    path("", include("apps.promotions.urls")),
    path("", include("apps.news.urls")),
    path("", include("apps.tradein.urls")),
    path("tai-khoan/", include("apps.accounts.urls")),
    path("gio-hang/", include("apps.cart.urls")),
    path("thanh-toan/", include("apps.payments.urls")),
    path("", include("apps.orders.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.catalog.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "apps.core.views.page_not_found"
