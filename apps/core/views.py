from django.shortcuts import render
from django.views.generic import TemplateView


class StyleguideView(TemplateView):
    """Trang xem nhanh các component dùng chung."""

    template_name = "core/styleguide.html"


def page_not_found(request, exception=None):
    return render(request, "core/404.html", status=404)
