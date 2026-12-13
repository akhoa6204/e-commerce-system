def site(request):
    from apps.catalog.models import Category

    from .models import store

    return {
        "STORE": store().as_store(),
        "nav_categories": Category.objects.filter(is_active=True, show_in_menu=True).order_by("order", "name"),
    }
