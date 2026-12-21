# Local development

Follow the root README. make doctor checks Node, pnpm, uv and Docker. make env preserves existing settings. If a key is missing, compare .env.example and add a unique DJANGO_SECRET_KEY generated with openssl rand -hex 40.

If Django reports connection refused, run docker compose ps and docker compose logs postgres. Check POSTGRES_PORT and start infrastructure before runserver. Database credentials initialize only on first volume creation. Keep existing volumes when troubleshooting. If changing REDIS_PORT update CELERY_BROKER_URL too.

Only the Django secret and database settings are consumed by Django today. Worker and execution settings reserve defaults for later phases.

Phase 1 uses host PostgreSQL port 5433 and Redis port 6379. Run make migrate and make create-local-user after infrastructure startup. The command refuses collisions with credentialed or privileged identities. Run make createsuperuser once and keep credentials private. Use make shell for Django inspection and make check for system checks.
