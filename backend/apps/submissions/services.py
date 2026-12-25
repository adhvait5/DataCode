from datetime import timedelta
from uuid import uuid4

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError

from apps.evaluations.models import EvaluationResult
from apps.progress.models import UserProgress

from .models import Submission


def attempt(pk, token):
    return Submission.objects.filter(pk=pk, celery_task_id=token)


def fail(pk, token, statuses):
    attempt(pk, token).filter(status__in=statuses).update(
        status="SYSTEM_ERROR",
        completed_at=timezone.now(),
        error_message="Execution unavailable. Contact the local operator.",
    )


def dispatch(pk, token):
    from .tasks import execute

    try:
        execute.apply_async(args=[str(pk)], task_id=token)
    except (OperationalError, RedisError, OSError):
        fail(pk, token, ["QUEUED"])


@transaction.atomic
def enqueue(user, revision, mode, source_code):
    token = str(uuid4())
    job = Submission.objects.create(
        user=user,
        problem_version=revision,
        mode=mode,
        source_code=source_code,
        celery_task_id=token,
    )
    transaction.on_commit(lambda: dispatch(job.pk, token))
    return job.pk


def recover(retry=False):
    # A queued message can safely be delivered again with the same claim token.
    cutoff = timezone.now() - timedelta(minutes=5)
    stale = Q(status__in=["RUNNING", "EVALUATING"], started_at__lt=cutoff)
    count = 0
    with transaction.atomic():
        candidates = stale | Q(status="QUEUED", created_at__lt=cutoff)
        if retry:
            candidates |= Q(status="SYSTEM_ERROR")
        for job in Submission.objects.select_for_update().filter(candidates):
            count += 1
            if job.status != "QUEUED" and not retry:
                fail(job.pk, job.celery_task_id, [job.status])
                continue
            if job.status != "QUEUED" or not job.celery_task_id:
                job.celery_task_id = str(uuid4())
                job.status = "QUEUED"
                job.started_at = job.completed_at = None
                job.error_message = ""
                job.save()
            transaction.on_commit(
                lambda pk=job.pk, token=job.celery_task_id: dispatch(pk, token)
            )
    return count


def record_attempt(job, result, direction):
    progress, _ = UserProgress.objects.select_for_update().get_or_create(
        user_id=job.user_id, problem_version_id=job.problem_version_id
    )
    progress.attempt_count += 1
    progress.last_attempted_at = job.completed_at
    if progress.status == "NOT_STARTED":
        progress.status = "ATTEMPTED"
    if result:
        best = progress.best_score
        if best is None or (
            result.score > best if direction == "MAXIMIZE" else result.score < best
        ):
            progress.best_score = result.score
            progress.best_submission = job
        if result.verdict == "ACCEPTED" and progress.first_solved_at is None:
            progress.status = "SOLVED"
            progress.first_solved_at = job.completed_at
    progress.save()


@transaction.atomic
def finish(pk, token, execution, status, grade=None, message=""):
    job = (
        attempt(pk, token)
        .select_for_update()
        .filter(status__in=["RUNNING", "EVALUATING"])
        .first()
    )
    if not job:
        return
    job.status = status
    job.stdout = execution.stdout
    job.stderr = execution.stderr
    job.execution_time_ms = execution.execution_time_ms
    job.runtime_image_digest = execution.runtime_image_digest
    job.completed_at = timezone.now()
    job.error_message = message or ("Logs truncated." if execution.truncated else "")
    job.save()
    if job.mode == "RUN":
        return
    config = job.problem_version.evaluationconfig
    result = None
    if grade:
        scores = dict(job.problem_version.benchmark_set.values_list("kind", "score"))
        result = EvaluationResult.objects.create(
            submission=job,
            metric=grade.metric,
            score=grade.score,
            verdict=grade.verdict,
            evaluator_version=grade.evaluator_version,
            acceptance_threshold=config.acceptance_threshold,
            baseline_score=scores["BASELINE"],
            reference_score=scores["REFERENCE"],
        )
    record_attempt(job, result, config.direction)
