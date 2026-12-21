from common.models import Entity
from django.db import models as m


class Submission(Entity):
    user = m.ForeignKey("users.User", m.PROTECT)
    problem_version = m.ForeignKey("problems.ProblemVersion", m.PROTECT)
    mode = m.CharField(max_length=8, choices=[("RUN", "Run"), ("SUBMIT", "Submit")])
    source_code = m.TextField()
    language = m.CharField(max_length=20, default="python")
    status = m.CharField(
        max_length=32,
        default="QUEUED",
        choices=[
            (x, x)
            for x in [
                "QUEUED",
                "RUNNING",
                "EVALUATING",
                "COMPLETED",
                "RUNTIME_ERROR",
                "TIME_LIMIT_EXCEEDED",
                "MEMORY_LIMIT_EXCEEDED",
                "INVALID_PREDICTIONS",
                "SYSTEM_ERROR",
            ]
        ],
    )
    celery_task_id = m.CharField(max_length=255, null=True, blank=True)
    runtime_image_digest = m.CharField(max_length=128, blank=True)
    stdout = m.TextField(blank=True)
    stderr = m.TextField(blank=True)
    error_message = m.TextField(blank=True)
    execution_time_ms = m.PositiveIntegerField(null=True, blank=True)
    peak_memory_mb = m.PositiveIntegerField(null=True, blank=True)
    started_at = m.DateTimeField(null=True, blank=True)
    completed_at = m.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            m.Index(fields=fields)
            for fields in (
                ["user", "-created_at"],
                ["problem_version", "user"],
                ["status", "started_at"],
            )
        ]
