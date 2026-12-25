from rest_framework import serializers as s

from apps.evaluations.models import EvaluationResult
from apps.progress.models import UserProgress

from .models import Submission


class Request(s.Serializer):
    problem_version = s.UUIDField()
    mode = s.ChoiceField(choices=["RUN", "SUBMIT"])
    source_code = s.CharField(max_length=65536, trim_whitespace=False)

    def validate_source_code(self, value):
        if not value.strip() or len(value.encode()) > 65536:
            raise s.ValidationError("Provide Python source up to 64 KiB.")
        return value


class Evaluation(s.ModelSerializer):
    class Meta:
        model = EvaluationResult
        fields = (
            "metric",
            "score",
            "verdict",
            "acceptance_threshold",
            "baseline_score",
            "reference_score",
            "evaluator_version",
        )


class Detail(s.ModelSerializer):
    evaluation = Evaluation(source="evaluationresult", read_only=True, allow_null=True)

    class Meta:
        model = Submission
        fields = (
            "id",
            "problem_version",
            "mode",
            "status",
            "stdout",
            "stderr",
            "error_message",
            "execution_time_ms",
            "created_at",
            "started_at",
            "completed_at",
            "evaluation",
        )


class Progress(s.ModelSerializer):
    class Meta:
        model = UserProgress
        fields = (
            "problem_version",
            "status",
            "attempt_count",
            "best_score",
            "best_submission",
            "first_solved_at",
            "last_attempted_at",
        )
