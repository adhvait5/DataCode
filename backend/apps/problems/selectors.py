from .models import ProblemVersion


def published():
    return (
        ProblemVersion.objects.filter(
            status="PUBLISHED",
            problem__is_archived=False,
            evaluationconfig__isnull=False,
        )
        .select_related("problem", "dataset_version", "evaluationconfig")
        .prefetch_related("problem__categories")
        .order_by("problem__slug")
    )
