from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied

from apps.progress.models import UserProgress
from apps.users.models import User

from .models import Submission


def practice_user():
    user = get_object_or_404(
        User,
        username=settings.LOCAL_PRACTICE_USERNAME,
        is_active=True,
        is_staff=False,
        is_superuser=False,
    )
    if (
        user.has_usable_password()
        or user.groups.exists()
        or user.user_permissions.exists()
    ):
        raise PermissionDenied
    return user


def submission(pk):
    return get_object_or_404(
        Submission.objects.select_related("evaluationresult"),
        pk=pk,
        user=practice_user(),
    )


def progress():
    return UserProgress.objects.filter(user=practice_user()).order_by(
        "-last_attempted_at"
    )
