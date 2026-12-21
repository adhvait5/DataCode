from common.admin import DraftChildAdmin, HistoryAdmin
from django.contrib import admin

from .models import Benchmark, EvaluationConfig, EvaluationResult


@admin.register(Benchmark)
class BenchmarkAdmin(DraftChildAdmin):
    list_display = ["model_name", "problem_version", "kind", "score"]
    list_filter = ["kind"]
    readonly_fields = ["score", "runtime_image_digest", "source_hash"]

    def get_exclude(self, request, obj=None):
        if obj and not self.has_change_permission(request, obj):
            return ["source_file"]
        return super().get_exclude(request, obj)


@admin.register(EvaluationConfig)
class ConfigAdmin(DraftChildAdmin):
    list_display = ["problem_version", "metric", "direction", "acceptance_threshold"]
    list_filter = ["metric"]


@admin.register(EvaluationResult)
class ResultAdmin(HistoryAdmin):
    list_display = ["submission", "metric", "score", "verdict"]
    list_filter = ["verdict", "metric"]
