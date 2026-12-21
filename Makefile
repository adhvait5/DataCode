export PATH := $(CURDIR)/.tools/node_modules/.bin:$(CURDIR)/.tools/bin:$(PATH)
.PHONY: doctor bootstrap env infra-up infra-down frontend backend test lint typecheck
doctor:
	@sh scripts/doctor.sh
env:
	@umask 077; test -e .env || sed "s/^DJANGO_SECRET_KEY=.*/DJANGO_SECRET_KEY=$$(openssl rand -hex 40)/" .env.example > .env
bootstrap: env
	uv sync --all-packages --locked
	pnpm install --frozen-lockfile
infra-up:
	docker compose up -d --wait
infra-down:
	docker compose down
frontend:
	pnpm --filter web dev
backend:
	.venv/bin/python backend/manage.py runserver 127.0.0.1:8000
test:
	.venv/bin/pytest backend
	pnpm --filter web test
lint:
	.venv/bin/ruff check backend
	pnpm --filter web lint
typecheck:
	pnpm --filter web typecheck
