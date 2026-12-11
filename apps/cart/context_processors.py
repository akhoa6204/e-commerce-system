from .services import count


def cart(request):
    if request.path.startswith(("/quan-tri/", "/static/", "/media/")):
        return {}
    return {"cart_count": count(request)}
