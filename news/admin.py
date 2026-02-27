from django.contrib import admin

from .models import Article, Review, Source, System


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "source_type", "url")
    search_fields = ("name", "slug")


@admin.register(System)
class SystemAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "source", "published_at", "category", "cve_id", "severity")
    list_filter = ("source", "category", "published_at")
    search_fields = ("title", "cve_id")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("article", "reviewer_name", "is_related_to_plant", "status", "updated_at")
    list_filter = ("status", "is_related_to_plant")
    search_fields = ("article__title", "reviewer_name")
