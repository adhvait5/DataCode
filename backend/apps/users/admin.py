from django.conf import settings
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class AccountAdmin(UserAdmin):
    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (
            not obj or obj.username != settings.LOCAL_PRACTICE_USERNAME
        )

    def has_delete_permission(self, request, obj=None):
        return bool(
            obj
            and obj.username != settings.LOCAL_PRACTICE_USERNAME
            and super().has_delete_permission(request, obj)
        )
