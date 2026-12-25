import json
from hashlib import sha256

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils.text import slugify

from apps.datasets.models import Dataset, DatasetColumn, DatasetVersion
from apps.datasets.validation import FILES, require, validate, verify
from apps.evaluations.models import EvaluationConfig

from .models import Category, Problem, ProblemVersion


def check_revision(revision):
    data = revision.dataset_version
    verify(data, revision.task_type)
    require(
        revision.description.strip()
        and revision.starter_code.strip()
        and revision.business_context.strip(),
        "Complete the description, business context and starter code.",
    )
    require(hasattr(revision, "evaluationconfig"), "Add an evaluation configuration.")
    config = revision.evaluationconfig
    config.full_clean()
    classification = revision.task_type == "BINARY_CLASSIFICATION"
    require(
        classification == (config.metric in {"ACCURACY", "F1", "ROC_AUC", "LOG_LOSS"}),
        "Metric incompatible with task.",
    )
    expected = (
        "MAXIMIZE"
        if config.metric in {"ACCURACY", "F1", "ROC_AUC", "R2"}
        else "MINIMIZE"
    )
    require(config.direction == expected, "Incorrect scoring direction.")
    prediction = (
        "BINARY_LABEL"
        if config.metric in {"ACCURACY", "F1"}
        else "PROBABILITY"
        if classification
        else "NUMERIC"
    )
    require(config.prediction_type == prediction, "Incorrect prediction type.")


def import_seed(folder):
    written = []
    try:
        with transaction.atomic():
            return _import(folder, written)
    except Exception:
        for field in written:
            field.delete(save=False)
        raise


def _import(folder, written):
    slug = folder.parent.name
    version = int(folder.name[1:])
    config = json.loads((folder / "problem.yaml").read_text())
    dictionary = json.loads((folder / "data_dictionary.yaml").read_text())
    pins = json.loads((folder / "checksums.json").read_text())
    digest = sha256()
    for name in [
        "problem.yaml",
        "data_dictionary.yaml",
        "checksums.json",
        "starter.py",
        "description.md",
        "generate.py",
    ]:
        digest.update(sha256((folder / name).read_bytes()).digest())
    content_hash = digest.hexdigest()
    assets = {name: (folder / name).read_bytes() for name in FILES}
    require(
        {k: sha256(v).hexdigest() for k, v in assets.items()} == pins,
        "Generated CSV checksum mismatch.",
    )
    existing = ProblemVersion.objects.filter(
        problem__slug=slug, version=version
    ).first()
    if existing:
        require(
            existing.content_hash == content_hash,
            "Conflicting seed. Create a new revision.",
        )
        check_revision(existing)
        require(
            existing.dataset_version.checksums == pins, "Stored data differs from seed."
        )
        return "unchanged"
    problem, created = Problem.objects.get_or_create(
        slug=slug,
        defaults={"title": config["title"], "difficulty": config["difficulty"]},
    )
    problem.full_clean()
    if created:
        for name in [folder.parent.parent.name.title(), config["category"]]:
            category, _ = Category.objects.get_or_create(
                slug=slugify(name), defaults={"name": name}
            )
            problem.categories.add(category)
    dataset, _ = Dataset.objects.get_or_create(
        slug=slug,
        defaults={"name": config["title"], "source": "Synthetic • generator v1"},
    )
    identifier, *_, target = dictionary
    data = DatasetVersion(
        dataset=dataset,
        version=version,
        id_column=identifier,
        target_column=target,
        generation_seed=config["seed"],
    )
    for name, attr in FILES.items():
        setattr(data, attr, ContentFile(assets[name], name=name))
    data.full_clean()
    columns = [
        DatasetColumn(
            dataset_version=data,
            name=name,
            data_type=spec[0],
            description=spec[1],
            nullable=spec[2] if len(spec) > 2 else False,
            role="IDENTIFIER"
            if name == identifier
            else "TARGET"
            if name == target
            else "FEATURE",
            display_order=i,
        )
        for i, (name, spec) in enumerate(dictionary.items())
    ]
    for k, v in validate(data, config["task_type"], columns).items():
        setattr(data, k, v)
    for name, attr in FILES.items():
        field = getattr(data, attr)
        field.save(name, ContentFile(assets[name]), save=False)
        written.append(field)
    data.save()
    for col in columns:
        col.full_clean()
        col.save()
    revision = ProblemVersion(
        problem=problem,
        version=version,
        dataset_version=data,
        task_type=config["task_type"],
        business_context=config["business_context"],
        description=(folder / "description.md").read_text(),
        starter_code=(folder / "starter.py").read_text(),
        content_hash=content_hash,
    )
    revision.full_clean()
    revision.save()
    EvaluationConfig.objects.create(problem_version=revision, **config["evaluation"])
    check_revision(revision)
    return "draft created"


@transaction.atomic
def clone_draft(source):
    """Reuse the versioned dataset and copy scoring rules without benchmark results."""
    problem = Problem.objects.select_for_update().get(pk=source.problem_id)
    latest = problem.problemversion_set.order_by("-version").first()
    draft = ProblemVersion.objects.create(
        problem=problem,
        version=latest.version + 1,
        dataset_version=source.dataset_version,
        task_type=source.task_type,
        business_context=source.business_context,
        description=source.description,
        starter_code=source.starter_code,
        cpu_limit=source.cpu_limit,
        memory_limit_mb=source.memory_limit_mb,
        time_limit_seconds=source.time_limit_seconds,
    )
    if hasattr(source, "evaluationconfig"):
        config = source.evaluationconfig
        EvaluationConfig.objects.create(
            problem_version=draft,
            metric=config.metric,
            direction=config.direction,
            prediction_type=config.prediction_type,
            acceptance_threshold=config.acceptance_threshold,
            metric_parameters=config.metric_parameters,
        )
    return draft
