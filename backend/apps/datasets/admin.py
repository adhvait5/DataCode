from common.admin import ProtectedAdmin
from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError

from .models import Dataset, DatasetColumn, DatasetVersion
from .validation import FILES, validate, verify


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


class DatasetForm(forms.ModelForm):
    class Meta:
        model = DatasetVersion
        exclude = ("train_row_count", "test_row_count", "checksums")

    def clean(self):
        cleaned = super().clean()
        if not self.errors:
            data = DatasetVersion(
                **{
                    key: cleaned[key]
                    for key in [
                        *FILES.values(),
                        "id_column",
                        "target_column",
                        "prediction_column",
                    ]
                }
            )
            for key, value in validate(data).items():
                setattr(self.instance, key, value)
        return cleaned


@admin.register(DatasetVersion)
class VersionAdmin(ProtectedAdmin):
    form = DatasetForm
    actions = ("check_data",)

    @admin.action(description="Validate files, checksums and data dictionary")
    def check_data(self, request, queryset):
        for data in queryset:
            try:
                verify(data)
            except ValidationError as exc:
                self.message_user(request, f"{data}: {exc}", level="ERROR")
            else:
                self.message_user(request, f"{data}: valid")

    def get_inlines(self, request, obj):
        return [] if obj and locked(obj) else self.inlines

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
