from django.contrib import admin

from .models import Order, OrderAdjustment, OrderEvent, OrderItem


class ItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class AdjustmentInline(admin.TabularInline):
    model = OrderAdjustment
    extra = 0


class EventInline(admin.TabularInline):
    model = OrderEvent
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["code", "full_name", "status", "payment_method", "payment_status", "total", "created_at"]
    list_filter = ["status", "payment_method", "payment_status", "channel"]
    search_fields = ["code", "full_name", "phone", "email"]
    inlines = [ItemInline, AdjustmentInline, EventInline]
