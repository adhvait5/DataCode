from django import forms
from django.contrib import admin
from django.db import models


class ProtectedAdmin(admin.ModelAdmin):
    list_per_page = 30
    formfield_overrides = {models.FileField: {"widget": forms.FileInput}}

    def has_delete_permission(self, request, obj=None):
        return False


class HistoryAdmin(ProtectedAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class DraftChildAdmin(ProtectedAdmin):
    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (
            obj is None or obj.problem_version.status == "DRAFT"
        )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "problem_version":
            kwargs["queryset"] = db_field.related_model.objects.filter(status="DRAFT")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
