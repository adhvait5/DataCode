# DataCode

Local machine learning interview practice for classification and regression. Phase 2 includes the Django database, draft administration, practice identity and dependency checks. The Next.js page remains a placeholder until the candidate UI phase.

## Start on macOS

Install Node 22, pnpm 10.20.0, uv and Docker with Compose v2. Start Docker. From the repository root run

```sh
make doctor
make bootstrap
make infra-up
make migrate
make create-local-user
make createsuperuser  # once, interactively
make backend
```

In a second terminal run `make frontend`. Visit [Next.js](http://127.0.0.1:3000) and [Django](http://127.0.0.1:8000). Stop each with Ctrl-C. Run `make infra-down` to stop infrastructure and retain the PostgreSQL volume.

Bootstrap creates a private .env on first use and installs locked dependencies including Python 3.12 through uv. Keep the local credentials off shared networks. Visit [Admin](http://127.0.0.1:8000/admin/) with your staff account. [Readiness](http://127.0.0.1:8000/ready/) checks PostgreSQL and Redis.

## Verify

Run `make test lint typecheck` after bootstrap. See [development](docs/local-development.md) and [testing](docs/testing.md).

## Design

Read the [architecture](docs/architecture.md), [schema](docs/database-schema.md), [security boundaries](docs/execution-security.md) and [roadmap](docs/implementation-plan.md). See [authoring](docs/problem-authoring.md) for the planned content workflow.

## Phase 2 problem bank

After migrations run `make seed` and `make validate-problems`. Inspect Customer Churn Prediction and House Price Prediction in [Admin](http://127.0.0.1:8000/admin/problems/problemversion/). Both remain drafts until Phase 5. See [candidate endpoints](docs/api.md) and [dataset authoring](docs/problem-authoring.md).

## Phase 3 evaluation

The [grading engine](docs/evaluation-engine.md) scores CSV bytes independently of Django. Run `.venv/bin/python -m pytest tests/evaluator` for its tests. Both tasks remain drafts.

## Phase 4 local runner

On Apple Silicon with Docker Desktop running, build and verify the restricted Python image.

```sh
make runner-image
make test-runner
```

The image contains NumPy, pandas, SciPy, scikit-learn and XGBoost. The integration suite runs all four benchmark scripts in disposable containers. See the [worker contract and local security limits](docs/execution-security.md). Celery integration and publication remain scheduled for Phase 5.
