from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.problems.models import ProblemVersion
from apps.problems.services import check_revision


class Command(BaseCommand):
    def handle(self, **options):
        for rev in ProblemVersion.objects.all():
            try:
                check_revision(rev)
            except ValidationError as exc:
                raise CommandError(f"{rev}: {exc}") from exc
            self.stdout.write(f"{rev}: valid")
