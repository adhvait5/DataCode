# Architecture

Phase 1 implements six Django apps, PostgreSQL persistence, draft Admin, health probes and a local practice identity. The candidate API, queue and grading flow below are planned.

Next.js and Monaco → same-origin /api/v1 proxy → Django REST Framework → PostgreSQL. Admin shares the Django service layer. Local practice uses a non-staff identity separate from the administrator. Preserve CSRF checks on writes.

Django apps own users, problems, datasets, submissions, evaluations and progress. PostgreSQL owns execution state. After commit enqueue only a UUID through Redis. A single Celery worker atomically claims queued work, invokes packages/runner, then sends bounded CSV data and private labels to packages/evaluator for official submissions. Store evaluation and progress atomically. Reject duplicate claims, record enqueue failure and reconcile stale jobs before retrying infrastructure failures.

Keep PostgreSQL and Redis in Compose, application processes on macOS and disposable execution containers separate. This keeps hot reload simple and Docker access outside HTTP handlers.

See [API](api.md), [Admin](django-admin.md) and [grading](evaluation-engine.md).

Phase 2 adds a read-only DRF catalog under /api/v1/. A shared selector enforces publication visibility. Explicit serializers exclude file paths, private labels, hashes and benchmark sources. Public file requests must match the allowlist and recorded checksum. Django Admin owns draft edits after initial import.
