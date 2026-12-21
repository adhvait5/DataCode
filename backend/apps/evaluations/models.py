from common.models import Entity
from common.storage import PrivateStorage, benchmark_path
from django.db import models as m

METRICS = [
    (x, x)
    for x in ["ACCURACY", "F1", "ROC_AUC", "LOG_LOSS", "MAE", "MSE", "RMSE", "R2"]
]


class EvaluationConfig(Entity):
    problem_version = m.OneToOneField("problems.ProblemVersion", m.PROTECT)
    metric = m.CharField(max_length=16, choices=METRICS)
    direction = m.CharField(
        max_length=10, choices=[("MAXIMIZE", "Maximize"), ("MINIMIZE", "Minimize")]
    )
    acceptance_threshold = m.FloatField()
    prediction_type = m.CharField(
        max_length=16,
        choices=[(x, x) for x in ("BINARY_LABEL", "PROBABILITY", "NUMERIC")],
    )
    metric_parameters = m.JSONField(default=dict, blank=True)


class EvaluationResult(Entity):
    submission = m.OneToOneField("submissions.Submission", m.PROTECT)
    metric = m.CharField(max_length=16, choices=METRICS)
    score = m.FloatField()
    verdict = m.CharField(
        max_length=20,
        choices=[("ACCEPTED", "Accepted"), ("BELOW_THRESHOLD", "Below threshold")],
    )
    baseline_score = m.FloatField()
    reference_score = m.FloatField()
    acceptance_threshold = m.FloatField()
    evaluator_version = m.CharField(max_length=64)


class Benchmark(Entity):
    problem_version = m.ForeignKey("problems.ProblemVersion", m.PROTECT)
    kind = m.CharField(
        max_length=16, choices=[("BASELINE", "Baseline"), ("REFERENCE", "Reference")]
    )
    model_name = m.CharField(max_length=128)
    source_file = m.FileField(
        storage=PrivateStorage(), upload_to=benchmark_path, max_length=255
    )
    score = m.FloatField(null=True, blank=True)
    runtime_image_digest = m.CharField(max_length=128, blank=True)
    source_hash = m.CharField(max_length=64, blank=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["problem_version", "kind"], name="unique_benchmark"
            )
        ]
