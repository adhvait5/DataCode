# Architecture

Phase 1 implements six Django apps, PostgreSQL persistence, draft Admin, health probes and a local practice identity. Phase 5 implements the API, queue and grading flow. The browser workspace follows in Phases 6 and 7.

Next.js and Monaco → same-origin /api/v1 proxy → Django REST Framework → PostgreSQL. Admin shares the Django service layer. Local practice uses a non-staff identity separate from the administrator. Preserve CSRF checks on writes.

Django apps own users, problems, datasets, submissions, evaluations and progress. PostgreSQL owns execution state. After commit enqueue only a UUID through Redis. A single Celery worker atomically claims queued work, invokes packages/runner, then sends bounded CSV data and private labels to packages/evaluator for official submissions. Store evaluation and progress atomically. Reject duplicate claims, record enqueue failure and reconcile stale jobs before retrying infrastructure failures.

Keep PostgreSQL and Redis in Compose, application processes on macOS and disposable execution containers separate. This keeps hot reload simple and Docker access outside HTTP handlers.

See [API](api.md), [Admin](django-admin.md) and [grading](evaluation-engine.md).

Phase 2 adds a read-only DRF catalog under /api/v1/. A shared selector enforces publication visibility. Explicit serializers exclude file paths, private labels, hashes and benchmark sources. Public file requests must match the allowlist and recorded checksum. Django Admin owns draft edits after initial import.

## Local recovery

Redis carries a UUID argument on the datacode queue. A conditional PostgreSQL update claims only QUEUED rows matching the Celery task ID. A worker can finalize only its own active claim. One transaction persists the terminal state, optional evaluation and locked progress update. Duplicate deliveries are harmless.

After a worker interruption, restart the worker and run `make recover-submissions`. This redelivers jobs queued for over five minutes with the same token and marks active claims older than five minutes SYSTEM_ERROR. After fixing the cause, run `.venv/bin/python backend/manage.py recover_submissions --retry` to requeue all system failures and stale active claims with fresh task IDs. Recovery is operator-triggered. Candidate failures are never retried. Rerun publication separately for failed drafts.
