from hashlib import sha256

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from apps.datasets.validation import read, require
from apps.evaluations.models import Benchmark

from .models import Problem, ProblemVersion
from .services import check_revision

SEEDS = {
    "customer-churn": ("classification", "Logistic regression"),
    "house-price-prediction": ("regression", "Linear regression"),
}


def prepare(revision):
    check_revision(revision)
    config = revision.evaluationconfig
    require(not config.metric_parameters, "Unsupported metric parameters.")
    require(revision.status == "DRAFT", "Expected a draft.")
    benchmarks = {b.kind: b for b in revision.benchmark_set.all()}
    if benchmarks:
        require(
            set(benchmarks) == {"BASELINE", "REFERENCE"}, "Both benchmarks required."
        )
        sources = {kind: read(b.source_file) for kind, b in benchmarks.items()}
    else:
        slug = revision.problem.slug
        require(
            slug in SEEDS and revision.version == 1, "Add private benchmarks in Admin."
        )
        folder = settings.ROOT / "problem_bank" / SEEDS[slug][0] / slug / "v1"
        sources = {
            kind: (folder / f"{kind.lower()}.py").read_bytes()
            for kind in ("BASELINE", "REFERENCE")
        }
    snapshot = (
        revision.updated_at,
        revision.dataset_version.checksums,
        config.metric,
        config.acceptance_threshold,
        config.direction,
        sources,
    )
    return sources, snapshot


def publish_validated(pk, snapshot, results):
    written = []
    try:
        with transaction.atomic():
            revision = ProblemVersion.objects.select_for_update().get(pk=pk)
            problem = Problem.objects.select_for_update().get(pk=revision.problem_id)
            previous = problem.problemversion_set.filter(status="PUBLISHED")
            require(
                not previous.filter(version__gte=revision.version).exists(),
                "Publish a newer revision.",
            )
            sources, current = prepare(revision)
            require(current == snapshot, "Draft changed during benchmarking.")
            require(
                len({digest for _, digest in results.values()}) == 1,
                "Runner image changed.",
            )
            for kind, source in sources.items():
                benchmark = revision.benchmark_set.filter(kind=kind).first()
                if benchmark is None:
                    name = (
                        "Training mean"
                        if kind == "BASELINE"
                        else SEEDS[revision.problem.slug][1]
                    )
                    benchmark = Benchmark(
                        problem_version=revision, kind=kind, model_name=name
                    )
                    benchmark.source_file.save(
                        f"{kind.lower()}.py", ContentFile(source), save=False
                    )
                    written.append(benchmark.source_file)
                benchmark.source_hash = sha256(source).hexdigest()
                benchmark.score, benchmark.runtime_image_digest = results[kind]
                benchmark.save()
            previous.update(status="RETIRED")
            revision.status = "PUBLISHED"
            revision.published_at = timezone.now()
            revision.save()
    except Exception:
        for field in written:
            field.delete(save=False)
        raise
