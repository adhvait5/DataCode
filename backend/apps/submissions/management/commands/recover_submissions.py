from django.core.management.base import BaseCommand

from apps.submissions.services import recover


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--retry", action="store_true")

    def handle(self, **options):
        return f"Reconciled {recover(options['retry'])} submissions"
