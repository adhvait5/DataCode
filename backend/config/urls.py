from django.conf import settings
from django.contrib import admin
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.urls import include, path
from redis import Redis, RedisError

admin.site.site_header = "DataCode Administration"
admin.site.site_title = "DataCode"


def index(request):
    return JsonResponse({"service": "DataCode"})


def health(request):
    return JsonResponse({"status": "ok", "service": "datacode-backend"})


def ready(request):
    dependencies = {}
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        dependencies["postgresql"] = "ok"
    except DatabaseError:
        dependencies["postgresql"] = "unavailable"
    try:
        with Redis.from_url(
            settings.CELERY_BROKER_URL,
            socket_connect_timeout=1,
            socket_timeout=1,
            retry_on_timeout=False,
        ) as client:
            client.ping()
        dependencies["redis"] = "ok"
    except (RedisError, ValueError):
        dependencies["redis"] = "unavailable"
    ok = "unavailable" not in dependencies.values()
    return JsonResponse(
        {"status": "ready" if ok else "unavailable", "dependencies": dependencies},
        status=200 if ok else 503,
    )


urlpatterns = [
    path("api/v1/", include("apps.submissions.urls")),
    path("api/v1/", include("apps.problems.urls")),
    path("", index),
    path("admin/", admin.site.urls),
    path("health/", health),
    path("ready/", ready),
]
