from django.contrib import admin

from .models import Review, ReviewImage


class ReviewImageInline(admin.TabularInline):
    model = ReviewImage
    extra = 0


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["product", "user", "rating", "is_visible", "created_at"]
    list_filter = ["rating", "is_visible"]
    search_fields = ["product__name", "user__email", "content"]
    raw_id_fields = ["user", "product", "variant", "order_item", "replied_by"]
    inlines = [ReviewImageInline]
