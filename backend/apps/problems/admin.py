from common.admin import ProtectedAdmin
from django.contrib import admin

from .models import Category, Problem, ProblemVersion


@admin.register(Category)
class CategoryAdmin(ProtectedAdmin):
    search_fields = ["name", "slug"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Problem)
class ProblemAdmin(ProtectedAdmin):
    list_display = ["title", "difficulty", "is_archived"]
    search_fields = ["title", "slug"]
    list_filter = ["difficulty", "categories", "is_archived"]
    prepopulated_fields = {"slug": ["title"]}


@admin.register(ProblemVersion)
class RevisionAdmin(ProtectedAdmin):
    list_display = ["problem", "version", "status", "task_type"]
    list_filter = ["status", "task_type"]
    search_fields = ["problem__title"]
    readonly_fields = [
        "status",
        "content_hash",
        "published_at",
        "created_at",
        "updated_at",
    ]

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (
            not obj or obj.status == "DRAFT"
        )
