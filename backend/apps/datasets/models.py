from common.models import Entity, Named
from common.storage import PrivateStorage, dataset_path, labels_path, public
from django.db import models as m


class Dataset(Named):
    source = m.TextField(blank=True)
    license = m.TextField(blank=True)


class DatasetVersion(Entity):
    dataset = m.ForeignKey(Dataset, m.PROTECT)
    version = m.PositiveIntegerField()
    train_file = m.FileField(storage=public, upload_to=dataset_path)
    test_file = m.FileField(storage=public, upload_to=dataset_path)
    sample_submission_file = m.FileField(storage=public, upload_to=dataset_path)
    hidden_labels_file = m.FileField(storage=PrivateStorage(), upload_to=labels_path)
    id_column = m.CharField(max_length=128)
    target_column = m.CharField(max_length=128)
    prediction_column = m.CharField(max_length=128, default="prediction")
    train_row_count = m.PositiveIntegerField(null=True, blank=True)
    test_row_count = m.PositiveIntegerField(null=True, blank=True)
    generation_seed = m.IntegerField(null=True, blank=True)
    checksums = m.JSONField(default=dict, blank=True)

    def __str__(self):
        return f"{self.dataset} v{self.version}"

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["dataset", "version"], name="dataset_revision"),
            m.CheckConstraint(
                condition=m.Q(version__gt=0), name="positive_dataset_revision"
            ),
        ]


class DatasetColumn(Entity):
    dataset_version = m.ForeignKey(DatasetVersion, m.PROTECT)
    name = m.CharField(max_length=128)
    data_type = m.CharField(max_length=64)
    description = m.TextField()
    role = m.CharField(
        max_length=16, choices=[(x, x) for x in ("IDENTIFIER", "FEATURE", "TARGET")]
    )
    nullable = m.BooleanField(default=False)
    display_order = m.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "name"]
        constraints = [
            m.UniqueConstraint(
                fields=["dataset_version", "name"], name="unique_dataset_column"
            )
        ]
