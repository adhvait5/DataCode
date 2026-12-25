# Verification

After bootstrap run make test lint typecheck and .venv/bin/python backend/manage.py check. pytest-django applies migrations to a separate test database (test_datacode by default). The database role needs CREATEDB. Tests exercise UUID identity, constraints, private storage, Admin permissions and simulated service failures. Run make migration-check after changes. Vitest renders the landing page. Check both HTTP roots manually and run docker compose ps after make infra-up.

Future gates
- Test immutable publication, permissions, serializer leaks, migrations and atomic progress with pytest-django and PostgreSQL.
- Test perfect, shuffled, missing, duplicate, unexpected, nonfinite and malformed predictions plus equality and both metric directions. Target 95% evaluator and 85% service coverage.
- Use controlled Docker fixtures for network, secret and label isolation, read-only inputs, deadlines, CPU, memory, processes, logs, links and cleanup.
- Exercise real Redis and Celery with duplicate delivery, broker loss, worker interruption and recovery.
- Use Playwright to filter, preview, edit, run, submit, compare, restore and verify progress for both task types. Include failed attempts. Gate releases on a clean build, no migration drift and all reference solutions passing.

Phase 2 tests regenerate both seeds in temporary storage, check repeated imports and conflicts, simulate published fixtures, exercise draft cloning, verify allowlisted downloads and reject malformed uploads and checksum drift. No development records are published.

Phase 3 adds tests/evaluator to make test. Run `.venv/bin/python -m pytest tests/evaluator` for just the scoring contract. Tests cover all eight metrics, ties, precision, CSV limits, ID alignment, private input errors and both regenerated datasets. The evaluator suite syntax checks benchmark scripts. The Phase 4 suite executes them in Docker.

## Phase 4

`make test` includes runner limit validation, cleanup on simulated Docker failures and log bounds without launching containers. With local Docker Desktop running, use `make runner-image` then `make test-runner`. The opt-in integration harness stands in for the future worker. It regenerates checksum-verified fixtures in temporary storage, executes each script separately and grades returned CSV bytes outside Docker. Both baselines must miss their threshold and both references must pass. No draft is published.

The suite verifies user identity, capabilities, seccomp, no-new-privileges, public inputs, read-only mounts, scratch limits, network isolation, cgroup quotas, OOM handling, deadlines, combined log bounds, missing and oversized output, symbolic and hard links, FIFOs and container cleanup.

Rebuild with `make runner-image` after supervisor changes. The Docker suite checks that detached children holding log pipes and a full PID table both allow the original predictions to be collected before the deadline. Each case also checks container cleanup.

## Phase 5

`make test-backend` covers publication, CSRF, identity scope, duplicate delivery, simulated broker failure, stale claims, transaction rollback, invalid predictions and best-score retention. After `make infra-up` and `make runner-image`, run `make test-pipeline` separately. It starts a solo Celery worker on a unique Redis queue with the PostgreSQL test database and temporary storage. Django's CSRF-enforcing test client polls real jobs for both seeded problems, checks Run Code, below-threshold submissions and a successful housing model, and verifies persisted progress. The regular suite skips this opt-in test.
