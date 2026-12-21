from common.models import Entity, Named
from django.db import models as m


class Category(Named):
    name = m.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "categories"


class Problem(Entity):
    title = m.CharField(max_length=200)
    slug = m.SlugField(unique=True)
    difficulty = m.CharField(
        max_length=10, choices=[(x, x) for x in ("EASY", "MEDIUM", "HARD")]
    )
    categories = m.ManyToManyField(Category, blank=True)
    is_archived = m.BooleanField(default=False)
    updated_at = m.DateTimeField(auto_now=True)

    class Meta:
        indexes = [m.Index(fields=["difficulty", "is_archived"])]


class ProblemVersion(Entity):
    problem = m.ForeignKey(Problem, m.PROTECT)
    version = m.PositiveIntegerField()
    task_type = m.CharField(
        max_length=32, choices=[(x, x) for x in ("BINARY_CLASSIFICATION", "REGRESSION")]
    )
    description = m.TextField(blank=True)
    business_context = m.TextField(blank=True)
    starter_code = m.TextField(blank=True)
    dataset_version = m.ForeignKey("datasets.DatasetVersion", m.PROTECT)
    status = m.CharField(
        max_length=16,
        choices=[(x, x) for x in ("DRAFT", "PUBLISHED", "RETIRED")],
        default="DRAFT",
    )
    time_limit_seconds = m.PositiveIntegerField(default=60)
    memory_limit_mb = m.PositiveIntegerField(default=2048)
    cpu_limit = m.PositiveIntegerField(default=2)
    content_hash = m.CharField(max_length=64, blank=True)
    published_at = m.DateTimeField(null=True, blank=True)
    updated_at = m.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.problem} v{self.version}"

    class Meta:
        indexes = [m.Index(fields=["problem", "status"])]
        constraints = [
            m.UniqueConstraint(fields=["problem", "version"], name="problem_revision"),
            m.UniqueConstraint(
                fields=["problem"],
                condition=m.Q(status="PUBLISHED"),
                name="one_published_revision",
            ),
            m.CheckConstraint(
                condition=m.Q(
                    version__gt=0,
                    time_limit_seconds__gt=0,
                    memory_limit_mb__gt=0,
                    cpu_limit__gt=0,
                ),
                name="positive_problem_limits",
            ),
        ]
