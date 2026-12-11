from django.contrib import admin

from .models import Brand, Category, Option, OptionColor, Product, ProductImage, ProductSpec, Tag


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "order", "is_active"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "origin", "is_active"]
    prepopulated_fields = {"slug": ["name"]}


class OptionInline(admin.TabularInline):
    model = Option
    extra = 0


class ImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0


class SpecInline(admin.TabularInline):
    model = ProductSpec
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "brand", "is_active", "sold_count"]
    list_filter = ["category", "brand", "is_active"]
    search_fields = ["name", "code"]
    inlines = [OptionInline, ImageInline, SpecInline]


@admin.register(OptionColor)
class OptionColorAdmin(admin.ModelAdmin):
    list_display = ["sku", "option", "color", "price", "stock", "is_default"]
    search_fields = ["sku", "option__product__name"]


admin.site.register(Tag)
