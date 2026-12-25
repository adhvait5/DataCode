"""Only this worker module invokes the sandbox."""

from hashlib import sha256

from config.celery import app
from django.utils import timezone

from apps.datasets.validation import FILES, read, require
from apps.problems.models import ProblemVersion

from .services import attempt, fail, finish


def inputs(revision):
    data = revision.dataset_version
    files = {}
    for name, field in FILES.items():
        content = read(getattr(data, field))
        require(
            sha256(content).hexdigest() == data.checksums[name],
            "Dataset checksum mismatch",
        )
        files[name] = content
    return files


def sandbox(revision, files, source, mode):
    from packages.runner import run

    return run(
        source=source,
        mode=mode,
        train=files["train.csv"],
        test=files["test.csv"],
        sample_submission=files["sample_submission.csv"],
        time_limit_seconds=revision.time_limit_seconds,
        memory_limit_mb=revision.memory_limit_mb,
        cpu_limit=revision.cpu_limit,
    )


def score(revision, files, predictions):
    from packages.evaluator import evaluate

    data = revision.dataset_version
    config = revision.evaluationconfig
    return evaluate(
        predictions,
        files["labels.csv"],
        id_column=data.id_column,
        target_column=data.target_column,
        prediction_column=data.prediction_column,
        metric=config.metric,
        acceptance_threshold=config.acceptance_threshold,
    )


@app.task(bind=True)
def execute(self, pk):
    from packages.evaluator import InvalidPredictions

    token = self.request.id
    jobs = attempt(pk, token)
    if not jobs.filter(status="QUEUED").update(
        status="RUNNING", started_at=timezone.now()
    ):
        return
    try:
        job = jobs.get()
        revision = job.problem_version
        files = inputs(revision)
        execution = sandbox(revision, files, job.source_code, job.mode)
        if job.mode == "RUN" or execution.status != "COMPLETED":
            finish(pk, token, execution, execution.status)
            return
        if not jobs.filter(status="RUNNING").update(status="EVALUATING"):
            return
        try:
            grade = score(revision, files, execution.predictions)
        except InvalidPredictions as exc:
            finish(pk, token, execution, "INVALID_PREDICTIONS", message=str(exc))
        else:
            finish(pk, token, execution, "COMPLETED", grade)
    except Exception:
        fail(pk, token, ["RUNNING", "EVALUATING"])
        raise


@app.task
def publish(pk):
    from apps.problems.publication import prepare, publish_validated

    revision = ProblemVersion.objects.get(pk=pk)
    if revision.status != "DRAFT":
        return
    sources, snapshot = prepare(revision)
    files = inputs(revision)
    results = {}
    for kind, source in sources.items():
        execution = sandbox(revision, files, source.decode(), "SUBMIT")
        require(execution.status == "COMPLETED", "Benchmark execution failed.")
        grade = score(revision, files, execution.predictions)
        require(
            (grade.verdict == "ACCEPTED") == (kind == "REFERENCE"),
            "Invalid benchmark threshold.",
        )
        results[kind] = (grade.score, execution.runtime_image_digest)
    publish_validated(pk, snapshot, results)
