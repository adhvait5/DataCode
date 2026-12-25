from django.core.management.base import BaseCommand, CommandError

from apps.problems.models import ProblemVersion
from apps.problems.publication import SEEDS
from apps.submissions.tasks import publish


class Command(BaseCommand):
    def handle(self, **options):
        for slug in SEEDS:
            revision = ProblemVersion.objects.filter(
                problem__slug=slug, version=1
            ).first()
            if not revision:
                raise CommandError("Run make seed first.")
            if revision.status == "DRAFT":
                publish.delay(str(revision.pk))
                self.stdout.write(f"{slug}: queued validation and publication")
            else:
                self.stdout.write(f"{slug}: {revision.status}")
