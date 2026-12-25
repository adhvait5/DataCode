import shutil
from runpy import run_path

import pytest
from apps.datasets.admin import DatasetForm
from apps.datasets.validation import FILES, verify
from apps.problems.models import ProblemVersion
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command

pytestmark = pytest.mark.django_db
ROOT = "/api/v1/problems/"
BASE = ROOT + "customer-churn/"


@pytest.fixture
def seed(settings, tmp_path):
    generate = run_path(str(settings.ROOT / "scripts/generate_datasets.py"))["generate"]
    bank = shutil.copytree(
        settings.ROOT / "problem_bank",
        tmp_path / "problem_bank",
        ignore=shutil.ignore_patterns("*.csv"),
    )
    settings.ROOT = tmp_path
    for manifest in bank.glob("*/*/v1/problem.yaml"):
        generate(manifest.parent)
    call_command("seed_problems")
    return ProblemVersion.objects.get(problem__slug="customer-churn")


def test_seed(seed, client, settings):
    seed.description = "Administrator edit"
    seed.save()
    call_command("seed_problems")
    seed.refresh_from_db()
    assert seed.description == "Administrator edit"
    assert ProblemVersion.objects.count() == 2
    assert seed.dataset_version.test_row_count == 250
    assert client.get(ROOT).json()["count"] == 0
    assert client.get("/api/v1/categories/").json() == []
    for child in [
        "",
        "dataset/",
        "dataset/files/train.csv/",
        "dataset/preview/",
        "dataset/dictionary/",
    ]:
        assert client.get(BASE + child).status_code == 404
    manifest = next(
        (settings.ROOT / "problem_bank").glob("classification/*/v1/description.md")
    )
    manifest.write_text("changed")
    with pytest.raises(CommandError):
        call_command("seed_problems")


def test_public_contract(seed, client):
    ProblemVersion.objects.update(status="PUBLISHED")
    assert client.get(ROOT).json()["count"] == 2
    response = client.get(
        ROOT, {"difficulty": "easy", "category": "classification", "search": "churn"}
    ).json()
    assert response["count"] == 1
    assert len(client.get("/api/v1/categories/").json()) == 4
    assert client.get(BASE).json()["evaluation"]["metric"] == "ROC_AUC"
    dataset = BASE + "dataset/"
    assert client.get(dataset).json()["train_row_count"] == 1000
    assert len(client.get(dataset + "dictionary/").json()) == 6
    preview = client.get(dataset + "preview/?file=test.csv").json()
    assert len(preview["rows"]) == 10 and "churn" not in preview["columns"]
    for name in ["train.csv", "test.csv", "sample_submission.csv"]:
        assert client.get(dataset + f"files/{name}/").status_code == 200
    for name in ["labels.csv", "hidden_labels_file", "reference.py", "..%2Flabels.csv"]:
        assert client.get(dataset + f"files/{name}/").status_code == 404
        assert client.get(dataset + "preview/", {"file": name}).status_code == 404
    seed.problem.is_archived = True
    seed.problem.save()
    assert client.get(BASE).status_code == 404
    seed.problem.is_archived = False
    seed.problem.save()
    seed.status = "RETIRED"
    seed.save()
    assert client.get(BASE).status_code == 404


@pytest.mark.parametrize(
    "bad", ["leak", "missing", "duplicate", "malformed", "bad_target", None]
)
def test_upload(seed, bad):
    data = seed.dataset_version
    uploads = {}
    for name, attr in FILES.items():
        with getattr(data, attr).open("rb") as f:
            content = f.read()
        if name == "test.csv" and bad == "leak":
            content = content.replace(b"tickets", b"churn")
        if name == "labels.csv":
            if bad == "missing":
                content = content.rsplit(b"\n", 2)[0]
            if bad == "duplicate":
                content += content.splitlines()[1]
            if bad == "malformed":
                content += b"1,2,3"
            if bad == "bad_target":
                content = content.replace(b",0\n", b",nan\n")
        uploads[attr] = SimpleUploadedFile(name, content)
    form = DatasetForm(
        {
            "dataset": data.dataset_id,
            "version": 2,
            "id_column": "customer_id",
            "target_column": "churn",
            "prediction_column": "prediction",
        },
        uploads,
    )
    if bad:
        assert not form.is_valid()
        assert form.non_field_errors()
    else:
        assert form.is_valid(), form.errors
        saved = form.save()
        assert saved.checksums == data.checksums
        assert saved.train_row_count == 1000


def test_drift(seed, client):
    seed.status = "PUBLISHED"
    seed.save()
    data = seed.dataset_version
    with data.test_file.open("ab") as f:
        f.write(b"corruption")
    with pytest.raises(ValidationError):
        verify(data)
    assert client.get(BASE + "dataset/files/test.csv/").status_code == 404


def test_clone(seed, admin_client):
    seed.status = "PUBLISHED"
    seed.save()
    response = admin_client.post(
        "/admin/problems/problemversion/",
        {"action": "new_draft", "_selected_action": [seed.pk]},
    )
    assert response.status_code == 302
    draft = seed.problem.problemversion_set.get(version=2)
    assert draft.status == "DRAFT" and draft.evaluationconfig.metric == "ROC_AUC"
    assert draft.dataset_version_id == seed.dataset_version_id
    seed.refresh_from_db()
    assert seed.status == "PUBLISHED"
