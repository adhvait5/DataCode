from unittest.mock import patch
from uuid import UUID

import pytest
from apps.datasets.models import Dataset, DatasetColumn, DatasetVersion
from apps.evaluations.models import Benchmark, EvaluationConfig, EvaluationResult
from apps.problems.models import Category, Problem, ProblemVersion
from apps.progress.models import UserProgress
from apps.submissions.models import Submission
from apps.users.models import User
from django.contrib import admin
from django.core.exceptions import SuspiciousFileOperation, ValidationError
from django.core.management import CommandError, call_command
from django.db import IntegrityError, OperationalError, transaction
from django.urls import reverse
from redis import RedisError

pytestmark = pytest.mark.django_db


@pytest.fixture
def revision():
    dataset = Dataset.objects.create(name="Training", slug="train")
    data = DatasetVersion.objects.create(
        dataset=dataset,
        version=1,
        hidden_labels_file="labels/test.csv",
        train_file="train.csv",
    )
    problem = Problem.objects.create(title="Sales", slug="sales", difficulty="EASY")
    return ProblemVersion.objects.create(
        problem=problem, dataset_version=data, version=1, task_type="REGRESSION"
    )


def reject(model, **kwargs):
    with pytest.raises(IntegrityError), transaction.atomic():
        model.objects.create(**kwargs)


def test_identity(settings):
    for _ in range(2):
        call_command("create_local_user")
    user = User.objects.get()
    assert isinstance(user.pk, UUID)
    assert not (user.has_usable_password() or user.is_staff or user.is_superuser)
    settings.LOCAL_PRACTICE_USERNAME = "staff"
    User.objects.create_superuser(username="staff", password="test-only")
    with pytest.raises(CommandError):
        call_command("create_local_user")


def test_versions(revision):
    data = revision.dataset_version
    reject(DatasetVersion, dataset=data.dataset, version=1)
    DatasetColumn.objects.create(dataset_version=data, name="feature")
    reject(DatasetColumn, dataset_version=data, name="feature")
    reject(Problem, slug="sales")
    with pytest.raises(ValidationError):
        Problem(title="X", slug="x", difficulty="UNKNOWN").full_clean()
    revision.status = "PUBLISHED"
    revision.save()
    for version, limits in [
        (1, {}),
        (0, {}),
        (2, {"cpu_limit": 0}),
        (2, {"status": "PUBLISHED"}),
    ]:
        reject(
            ProblemVersion,
            problem=revision.problem,
            dataset_version=data,
            version=version,
            **limits,
        )


def test_storage(revision):
    data = revision.dataset_version
    assert "/public/" in data.train_file.path
    assert "/private/" in data.hidden_labels_file.path
    with pytest.raises(ValueError):
        _ = data.hidden_labels_file.url
    with pytest.raises(SuspiciousFileOperation):
        data.hidden_labels_file.storage.path("../public/x")


def test_integrity(revision):
    user = User.objects.create_user("alice")
    keys = {"user": user, "problem_version": revision}
    attempt = Submission.objects.create(**keys, mode="SUBMIT")
    assert attempt.status == "QUEUED"
    reject(Submission, **keys, execution_time_ms=-1)
    progress = UserProgress.objects.create(**keys, best_submission=attempt)
    progress.full_clean()
    reject(UserProgress, **keys)
    progress.user = User.objects.create_user("bob")
    with pytest.raises(ValidationError):
        progress.full_clean()
    reject(UserProgress, user=progress.user, problem_version=revision, attempt_count=-1)
    for model, fields in [
        (EvaluationConfig, {"problem_version": revision, "acceptance_threshold": 1}),
        (Benchmark, {"problem_version": revision, "kind": "REFERENCE"}),
        (
            EvaluationResult,
            {
                "submission": attempt,
                "score": 1,
                "baseline_score": 2,
                "reference_score": 1,
                "acceptance_threshold": 1,
            },
        ),
    ]:
        model.objects.create(**fields)
        reject(model, **fields)
    with pytest.raises(IntegrityError):
        revision.delete()


def test_admin(client, admin_client, revision):
    for model in (
        User,
        Dataset,
        DatasetVersion,
        DatasetColumn,
        Problem,
        ProblemVersion,
        Category,
        Benchmark,
        EvaluationConfig,
        EvaluationResult,
        Submission,
        UserProgress,
    ):
        assert admin.site.is_registered(model)
        url = reverse(f"admin:{model._meta.label_lower.replace('.', '_')}_changelist")
        assert admin_client.get(url).status_code == 200
    client.force_login(User.objects.create_user("visitor"))
    assert client.get("/admin/").status_code == 302
    for model in (Submission, EvaluationResult, UserProgress):
        assert (
            admin_client.get(
                reverse(f"admin:{model._meta.label_lower.replace('.', '_')}_add")
            ).status_code
            == 403
        )
    benchmark = Benchmark.objects.create(
        problem_version=revision, kind="REFERENCE", source_file="model.py"
    )
    for status in ("DRAFT", "RETIRED"):
        revision.status = status
        revision.save()
        for obj in (revision, revision.dataset_version, benchmark):
            url = reverse(
                f"admin:{obj._meta.label_lower.replace('.', '_')}_change", args=[obj.pk]
            )
            response = admin_client.get(url)
            assert response.status_code == 200
            assert response.context["has_change_permission"] == (status == "DRAFT")


def test_health(client):
    assert client.get("/health/").json()["status"] == "ok"
    with patch("config.urls.Redis.from_url") as redis:
        assert client.get("/ready/").status_code == 200
        redis.side_effect = RedisError("sensitive")
        with patch(
            "config.urls.connection.cursor", side_effect=OperationalError("password")
        ):
            result = client.get("/ready/")
            assert result.status_code == 503
            assert result.json() == {
                "status": "unavailable",
                "dependencies": {"redis": "unavailable", "postgresql": "unavailable"},
            }
