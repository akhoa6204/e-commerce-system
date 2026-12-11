from django.contrib import admin

from .models import Promotion, PromotionPlacement, PromotionUsage, SavedCoupon


class PlacementInline(admin.TabularInline):
    model = PromotionPlacement
    extra = 0


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "code", "is_active", "starts_at", "ends_at", "used_count"]
    list_filter = ["kind", "is_active", "audience"]
    search_fields = ["name", "code", "title"]
    prepopulated_fields = {"slug": ["name"]}
    filter_horizontal = ["categories", "brands", "products", "bundle_categories", "bundle_products"]
    inlines = [PlacementInline]


admin.site.register(PromotionUsage)
admin.site.register(SavedCoupon)
