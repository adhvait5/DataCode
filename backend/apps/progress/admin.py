from common.admin import HistoryAdmin
from django.contrib import admin

from .models import UserProgress


@admin.register(UserProgress)
class ProgressAdmin(HistoryAdmin):
    list_display = ["user", "problem_version", "status", "attempt_count", "best_score"]
    list_filter = ["status"]
    search_fields = ["user__username"]
