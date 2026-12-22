from django.apps import AppConfig


class RecommendationsConfig(AppConfig):
    name = "apps.recommendations"
    verbose_name = "Tìm kiếm và gợi ý"

    def ready(self):
        from . import signals  # noqa: F401
