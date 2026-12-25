from datetime import timedelta
from unittest.mock import Mock

import pytest
from apps.evaluations.models import EvaluationResult
from apps.progress.models import UserProgress
from apps.submissions import services, tasks
from apps.submissions.models import Submission
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client
from django.utils import timezone

from packages.runner import Execution

pytestmark = pytest.mark.django_db
URL = "/api/v1/submissions/"


def output(data=None, status="COMPLETED"):
    return Execution(status, "sha256:test", 12, "ok", "", False, data)


def perfect(revision):
    data = revision.dataset_version
    return tasks.inputs(revision)["labels.csv"].replace(
        data.target_column.encode(), b"prediction", 1
    )


@pytest.fixture
def ready(seed, monkeypatch):
    call_command("create_local_user")

    def fake(revision, files, source, mode):
        return output(
            perfect(revision) if "sklearn" in source else files["sample_submission.csv"]
        )

    monkeypatch.setattr(tasks, "sandbox", fake)
    tasks.publish.run(str(seed.pk))
    seed.refresh_from_db()
    assert seed.status == "PUBLISHED"
    assert seed.benchmark_set.count() == 2
    return seed


def post(client, revision, mode="SUBMIT"):
    return client.post(
        URL,
        {"problem_version": str(revision.pk), "mode": mode, "source_code": "print(1)"},
        content_type="application/json",
    )


def deliver(job):
    tasks.execute.apply(args=[str(job.pk)], task_id=job.celery_task_id, throw=True)
    job.refresh_from_db()


def test_api(ready, monkeypatch, django_capture_on_commit_callbacks):
    client = Client(enforce_csrf_checks=True)
    assert post(client, ready).status_code == 403
    client.defaults["HTTP_X_CSRFTOKEN"] = client.get("/api/v1/csrf/").json()[
        "csrfToken"
    ]
    send = Mock()
    monkeypatch.setattr(tasks.execute, "apply_async", send)
    with django_capture_on_commit_callbacks(execute=True):
        response = post(client, ready)
        assert response.status_code == 202
        send.assert_not_called()
    job = Submission.objects.get()
    send.assert_called_once_with(args=[str(job.pk)], task_id=job.celery_task_id)
    run = Mock(return_value=output(perfect(ready)))
    monkeypatch.setattr(tasks, "sandbox", run)
    deliver(job)
    deliver(job)
    run.assert_called_once()
    data = client.get(f"{URL}{job.pk}/").json()
    assert data["evaluation"]["score"] == 1
    assert data["evaluation"]["baseline_score"] == 0.5
    assert "source_code" not in data and "source_file" not in str(data)
    assert client.get("/api/v1/progress/").json()[0]["attempt_count"] == 1
    monkeypatch.setattr(
        tasks,
        "sandbox",
        lambda *a: output(tasks.inputs(ready)["sample_submission.csv"]),
    )
    post(client, ready)
    deliver(Submission.objects.exclude(pk=job.pk).get())
    progress = UserProgress.objects.get()
    assert progress.best_submission == job and progress.status == "SOLVED"
    assert progress.attempt_count == 2


def test_run_and_invalid(ready, client, monkeypatch):
    monkeypatch.setattr(tasks, "sandbox", lambda *a: output(b"bad"))
    post(client, ready, "RUN")
    job = Submission.objects.get()
    deliver(job)
    assert job.status == "COMPLETED" and not UserProgress.objects.exists()
    post(client, ready)
    job = Submission.objects.get(mode="SUBMIT")
    deliver(job)
    assert job.status == "INVALID_PREDICTIONS"
    assert UserProgress.objects.get().status == "ATTEMPTED"
    assert not EvaluationResult.objects.exists()


def test_broker_and_recovery(
    ready, client, monkeypatch, django_capture_on_commit_callbacks
):
    monkeypatch.setattr(
        tasks.execute, "apply_async", Mock(side_effect=ConnectionError("private"))
    )
    with django_capture_on_commit_callbacks(execute=True):
        post(client, ready)
    job = Submission.objects.get()
    assert job.status == "SYSTEM_ERROR" and "private" not in job.error_message
    old = job.celery_task_id
    assert services.recover(retry=True) == 1
    deliver(job)
    assert job.status == "QUEUED" and job.celery_task_id != old
    job.status = "RUNNING"
    job.started_at = timezone.now() - timedelta(minutes=6)
    job.save()
    assert services.recover() == 1
    services.finish(job.pk, job.celery_task_id, output(), "RUNTIME_ERROR")
    job.refresh_from_db()
    assert job.status == "SYSTEM_ERROR" and not UserProgress.objects.exists()


def test_failure_atomic(ready, client, monkeypatch):
    post(client, ready)
    job = Submission.objects.get()
    monkeypatch.setattr(services, "record_attempt", Mock(side_effect=RuntimeError))
    with pytest.raises(RuntimeError):
        deliver(job)
    job.refresh_from_db()
    assert job.status == "SYSTEM_ERROR"
    assert not EvaluationResult.objects.exists()


def test_reject_draft(seed, client, monkeypatch):
    assert post(client, seed).status_code == 404
    monkeypatch.setattr(tasks, "sandbox", lambda *a: output(perfect(seed)))
    with pytest.raises(ValidationError):
        tasks.publish.run(str(seed.pk))
    seed.refresh_from_db()
    assert seed.status == "DRAFT" and not seed.benchmark_set.exists()


def test_publish_newer_revision(
    ready, admin_client, monkeypatch, django_capture_on_commit_callbacks
):
    from apps.problems.services import clone_draft
    from django.core.files.base import ContentFile

    draft = clone_draft(ready)
    for benchmark in ready.benchmark_set.all():
        with benchmark.source_file.open("rb") as stream:
            draft.benchmark_set.create(
                kind=benchmark.kind,
                model_name=benchmark.model_name,
                source_file=ContentFile(stream.read(), name="model.py"),
            )
    monkeypatch.setattr(tasks.publish, "delay", tasks.publish.run)
    with django_capture_on_commit_callbacks(execute=True):
        admin_client.post(
            "/admin/problems/problemversion/",
            {"action": "publish_draft", "_selected_action": [draft.pk]},
        )
    ready.refresh_from_db()
    draft.refresh_from_db()
    assert ready.status == "RETIRED" and draft.status == "PUBLISHED"
    assert ready.benchmark_set.count() == 2


def test_practice_scope(ready, client, admin_user, admin_client):
    foreign = Submission.objects.create(
        user=admin_user, problem_version=ready, mode="RUN", source_code="pass"
    )
    assert client.get(f"{URL}{foreign.pk}/").status_code == 404
    assert post(admin_client, ready).status_code == 202
    assert Submission.objects.exclude(pk=foreign.pk).get().user.is_staff is False
