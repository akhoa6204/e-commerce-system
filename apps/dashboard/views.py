from django.views.generic import TemplateView

from apps.core.mixins import StaffRequiredMixin


class DashboardView(StaffRequiredMixin, TemplateView):
    template_name = "dashboard/index.html"
