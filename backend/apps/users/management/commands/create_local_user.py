from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.users.models import User


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, **options):
        name = settings.LOCAL_PRACTICE_USERNAME
        candidate = User(username=name)
        candidate.set_unusable_password()
        candidate.full_clean(validate_unique=False)
        user, created = User.objects.get_or_create(
            username=name, defaults={"password": candidate.password}
        )
        if (
            user.is_staff
            or user.is_superuser
            or user.has_usable_password()
            or not user.is_active
            or user.groups.exists()
            or user.user_permissions.exists()
        ):
            raise CommandError("Practice username conflicts with an existing account")
        return "Created practice identity" if created else "Practice identity ready"
