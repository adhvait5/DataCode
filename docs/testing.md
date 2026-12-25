# Verification

After bootstrap run make test lint typecheck and .venv/bin/python backend/manage.py check. pytest-django applies migrations to a separate test database (test_datacode by default). The database role needs CREATEDB. Tests exercise UUID identity, constraints, private storage, Admin permissions and simulated service failures. Run make migration-check after changes. Vitest renders the landing page. Check both HTTP roots manually and run docker compose ps after make infra-up.

Future gates
- Test immutable publication, permissions, serializer leaks, migrations and atomic progress with pytest-django and PostgreSQL.
- Test perfect, shuffled, missing, duplicate, unexpected, nonfinite and malformed predictions plus equality and both metric directions. Target 95% evaluator and 85% service coverage.
- Use controlled Docker fixtures for network, secret and label isolation, read-only inputs, deadlines, CPU, memory, processes, logs, links and cleanup.
- Exercise real Redis and Celery with duplicate delivery, broker loss, worker interruption and recovery.
- Use Playwright to filter, preview, edit, run, submit, compare, restore and verify progress for both task types. Include failed attempts. Gate releases on a clean build, no migration drift and all reference solutions passing.

Phase 2 tests regenerate both seeds in temporary storage, check repeated imports and conflicts, simulate published fixtures, exercise draft cloning, verify allowlisted downloads and reject malformed uploads and checksum drift. No development records are published.

Phase 3 adds tests/evaluator to make test. Run `.venv/bin/python -m pytest tests/evaluator` for just the scoring contract. Tests cover all eight metrics, ties, precision, CSV limits, ID alignment, private input errors and both regenerated datasets. Benchmark scripts are syntax checked only. Execute them in the restricted Phase 4 runner.
