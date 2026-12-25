from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.problems.services import import_seed


class Command(BaseCommand):
    def handle(self, **options):
        for manifest in sorted(
            (settings.ROOT / "problem_bank").glob("*/*/v*/problem.yaml")
        ):
            try:
                self.stdout.write(
                    f"{manifest.parent.parent.name}: {import_seed(manifest.parent)}"
                )
            except (OSError, ValueError, KeyError, ValidationError) as exc:
                raise CommandError(str(exc)) from exc
