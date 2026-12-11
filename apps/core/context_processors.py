from django.conf import settings


def site(request):
    from apps.catalog.models import Category

    return {
        "STORE": settings.STORE,
        "nav_categories": Category.objects.filter(is_active=True, show_in_menu=True).order_by("order", "name"),
    }
