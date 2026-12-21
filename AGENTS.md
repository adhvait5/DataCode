# DataCode engineering guide

Work within the requested phase in docs/implementation-plan.md. Document interface changes with their tests. Keep services local and defer public accounts, payments, AI and leaderboards.

- Use pnpm for frontend and uv for Python. Commit both lockfiles with dependency changes. Keep secrets and runtime storage ignored.
- Use Django migrations. Set AUTH_USER_MODEL before initial migrations. Keep views thin, use explicit serializer fields, put transactions in services and reads in selectors. Use Django Admin for content management.
- Preserve published revisions. Never expose hidden labels or reference code through candidate endpoints or containers.
- Never execute submissions on the host. Only the worker invokes packages/runner. Keep packages/evaluator free of framework and storage dependencies. Read docs/execution-security.md before changing either boundary.
- Run make test lint typecheck and Django checks. Report unavailable integration checks. Add regression tests with behavior changes.

After model edits run make migrations, inspect the migration files and run make migration-check. Keep users.User in the first migration. Use make test-backend against the isolated PostgreSQL test database. Keep practice and staff identities separate.
