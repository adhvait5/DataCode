from common.admin import ProtectedAdmin
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.submissions.tasks import publish

from .models import Category, Problem, ProblemVersion
from .services import check_revision, clone_draft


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
    actions = ("validate_draft", "new_draft", "publish_draft")

    @admin.action(
        description="Validate benchmarks and publish draft", permissions=["change"]
    )
    def publish_draft(self, request, queryset):
        for revision in queryset.filter(status="DRAFT"):
            transaction.on_commit(lambda pk=str(revision.pk): publish.delay(pk))
            self.message_user(request, f"Requested benchmark validation for {revision}")

    @admin.action(description="Copy into a new draft revision", permissions=["add"])
    def new_draft(self, request, queryset):
        for source in queryset:
            draft = clone_draft(source)
            self.message_user(request, f"Created {draft}")

    @admin.action(description="Validate content, dataset and scoring configuration")
    def validate_draft(self, request, queryset):
        for revision in queryset:
            try:
                check_revision(revision)
            except ValidationError as exc:
                self.message_user(request, f"{revision}: {exc}", level="ERROR")
            else:
                self.message_user(request, f"{revision}: valid")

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
