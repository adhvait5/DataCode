from common.admin import HistoryAdmin
from django.contrib import admin

from .models import Submission


@admin.register(Submission)
class SubmissionAdmin(HistoryAdmin):
    list_display = ["id", "user", "problem_version", "mode", "status", "created_at"]
    list_filter = ["mode", "status"]
    search_fields = ["user__username", "problem_version__problem__title"]
