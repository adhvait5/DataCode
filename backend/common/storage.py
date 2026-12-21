from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateStorage(FileSystemStorage):
    def __init__(self):
        super().__init__(location=settings.STORAGE_ROOT / "private")

    def url(self, name):
        raise ValueError("Private files have no public URL")


def public():
    return FileSystemStorage(
        location=settings.STORAGE_ROOT / "public", base_url="/datasets/"
    )


def dataset_path(instance, name):
    return f"datasets/{instance.pk}/{name}"


def labels_path(instance, name):
    return f"labels/{instance.pk}/{name}"


def benchmark_path(instance, name):
    return f"benchmarks/{instance.problem_version_id}/{instance.kind}/{name}"
