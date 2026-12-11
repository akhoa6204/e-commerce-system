from django.views.generic import TemplateView

from apps.core.mixins import StaffRequiredMixin
from apps.orders.models import Order

from . import stats


class DashboardView(StaffRequiredMixin, TemplateView):
    template_name = "dashboard/index.html"

    def get_template_names(self):
        if self.request.headers.get("HX-Request"):
            return ["dashboard/partials/revenue.html"]
        return [self.template_name]

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        period = self.request.GET.get("ky", "14")
        if period not in dict(stats.PERIODS):
            period = "14"
        ctx.update(period=period, periods=stats.PERIODS, chart=stats.revenue_series(period))
        if not self.request.headers.get("HX-Request"):
            ctx.update(today=stats.today_stats(), todo=stats.todo_counts(), best=stats.best_sellers(),
                       latest=Order.objects.select_related("user")[:6], low_stock=stats.low_stock_qs()[:6])
        return ctx
