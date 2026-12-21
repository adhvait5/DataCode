from common.admin import ProtectedAdmin
from django.contrib import admin

from .models import Dataset, DatasetColumn, DatasetVersion


@admin.register(Dataset)
class DatasetAdmin(ProtectedAdmin):
    search_fields = ["name", "slug"]
    prepopulated_fields = {"slug": ["name"]}


class ColumnInline(admin.TabularInline):
    model = DatasetColumn
    extra = 0
    can_delete = False


def locked(version):
    return version.problemversion_set.exclude(status="DRAFT").exists()


@admin.register(DatasetVersion)
class VersionAdmin(ProtectedAdmin):
    inlines = [ColumnInline]
    list_display = ["dataset", "version", "train_row_count", "test_row_count"]
    search_fields = ["dataset__name"]
    readonly_fields = ["checksums", "train_row_count", "test_row_count", "created_at"]

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (
            not obj or not locked(obj)
        )

    def get_exclude(self, request, obj=None):
        if obj and not self.has_change_permission(request, obj):
            return ["hidden_labels_file"]
        return super().get_exclude(request, obj)


@admin.register(DatasetColumn)
class ColumnAdmin(ProtectedAdmin):
    list_display = ["name", "dataset_version", "role", "data_type"]
    list_filter = ["role"]
    search_fields = ["name"]

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (
            not obj or not locked(obj.dataset_version)
        )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        kwargs["queryset"] = DatasetVersion.objects.exclude(
            problemversion__status__in=["PUBLISHED", "RETIRED"]
        )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
