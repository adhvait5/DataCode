from common.models import Entity
from django.core.exceptions import ValidationError
from django.db import models as m


class UserProgress(Entity):
    user = m.ForeignKey("users.User", m.PROTECT)
    problem_version = m.ForeignKey("problems.ProblemVersion", m.PROTECT)
    status = m.CharField(
        max_length=16,
        choices=[(x, x) for x in ("NOT_STARTED", "ATTEMPTED", "SOLVED")],
        default="NOT_STARTED",
    )
    attempt_count = m.PositiveIntegerField(default=0)
    best_score = m.FloatField(null=True, blank=True)
    best_submission = m.ForeignKey(
        "submissions.Submission", m.PROTECT, null=True, blank=True
    )
    first_solved_at = m.DateTimeField(null=True, blank=True)
    last_attempted_at = m.DateTimeField(null=True, blank=True)
    updated_at = m.DateTimeField(auto_now=True)

    def clean(self):
        if (
            self.best_submission_id
            and not self._meta.get_field("best_submission")
            .related_model.objects.filter(
                pk=self.best_submission_id,
                user_id=self.user_id,
                problem_version_id=self.problem_version_id,
                mode="SUBMIT",
            )
            .exists()
        ):
            raise ValidationError(
                {
                    "best_submission": "Select an official submission for this user and version."
                }
            )

    class Meta:
        verbose_name_plural = "user progress"
        constraints = [
            m.UniqueConstraint(
                fields=["user", "problem_version"], name="unique_user_progress"
            )
        ]
        indexes = [m.Index(fields=["user", "status"])]
