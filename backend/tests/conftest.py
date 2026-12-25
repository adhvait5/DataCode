import shutil
from runpy import run_path

import pytest
from apps.problems.models import ProblemVersion
from django.core.management import call_command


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
