from django.contrib import admin

from .models import NewsSettings, Post, PostCategory, PostImage


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "status", "published_at", "is_featured", "view_count"]
    list_filter = ["status", "category", "is_featured"]
    search_fields = ["title", "tags"]
    prepopulated_fields = {"slug": ["title"]}
    filter_horizontal = ["products"]


admin.site.register(PostCategory)
admin.site.register(PostImage)
admin.site.register(NewsSettings)
