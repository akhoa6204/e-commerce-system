from django.contrib import admin

from .models import CheckItem, CheckOption, DeviceType, TradeBonus, TradeIn, TradePrice


class CheckOptionInline(admin.TabularInline):
    model = CheckOption
    extra = 0


@admin.register(CheckItem)
class CheckItemAdmin(admin.ModelAdmin):
    list_display = ["name", "device_type", "brand", "order"]
    list_filter = ["device_type", "brand"]
    inlines = [CheckOptionInline]


@admin.register(TradePrice)
class TradePriceAdmin(admin.ModelAdmin):
    list_display = ["model_name", "variant", "brand", "device_type", "price_a", "price_b", "price_c", "is_active"]
    list_filter = ["device_type", "brand"]
    search_fields = ["model_name"]


@admin.register(TradeIn)
class TradeInAdmin(admin.ModelAdmin):
    list_display = ["code", "full_name", "phone", "model_name", "grade", "offer_price", "status", "channel", "created_at"]
    list_filter = ["status", "channel", "device_type"]
    search_fields = ["code", "phone", "full_name", "model_name"]


admin.site.register(DeviceType)
admin.site.register(TradeBonus)
