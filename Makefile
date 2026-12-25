export PATH := $(CURDIR)/.tools/node_modules/.bin:$(CURDIR)/.tools/bin:$(PATH)
.PHONY: doctor bootstrap env infra-up infra-down frontend backend test lint typecheck
doctor:
	@sh scripts/doctor.sh
env:
	@umask 077; test -e .env || sed "s/^DJANGO_SECRET_KEY=.*/DJANGO_SECRET_KEY=$$(openssl rand -hex 40)/" .env.example > .env
bootstrap: env
	env uv sync --all-packages --locked
	env pnpm install --frozen-lockfile
infra-up:
	docker compose up -d --wait
infra-down:
	docker compose down
frontend:
	env pnpm --filter web dev
backend:
	.venv/bin/python backend/manage.py runserver 127.0.0.1:8000
test:
	.venv/bin/pytest backend tests/evaluator tests/runner
	env pnpm --filter web test
lint:
	.venv/bin/ruff check backend packages/runner tests/runner tests/integration/test_runner.py packages/evaluator tests/evaluator problem_bank/*/*/v*/baseline.py problem_bank/*/*/v*/reference.py
	env pnpm --filter web lint
typecheck:
	env pnpm --filter web typecheck

DJANGO = .venv/bin/python backend/manage.py
.PHONY: migrations migrate migration-check create-local-user createsuperuser shell check test-backend
migrations:
	$(DJANGO) makemigrations
migrate createsuperuser shell check:
	$(DJANGO) $@
migration-check:
	$(DJANGO) makemigrations --check --dry-run
create-local-user:
	$(DJANGO) create_local_user
test-backend:
	.venv/bin/pytest backend

.PHONY: seed validate-problems generate-datasets
generate-datasets:
	.venv/bin/python scripts/generate_datasets.py
seed: generate-datasets
	$(DJANGO) seed_problems
validate-problems:
	$(DJANGO) validate_problems

.PHONY: runner-image test-runner
runner-image:
	docker build --platform linux/arm64 -t datacode-runner:phase4 packages/runner/image
test-runner:
	env DATACODE_TEST_RUNNER=1 .venv/bin/pytest -q -s tests/integration/test_runner.py

.PHONY: worker publish-problems recover-submissions
worker:
	env PYTHONPATH=backend:. .venv/bin/celery -A config.celery:app worker --pool=solo --concurrency=1 --loglevel=INFO
publish-problems:
	$(DJANGO) publish_problems
recover-submissions:
	$(DJANGO) recover_submissions

.PHONY: test-pipeline
test-pipeline:
	env DATACODE_TEST_PIPELINE=1 .venv/bin/pytest -q -s backend/tests/test_live_pipeline.py
