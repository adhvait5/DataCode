# DataCode

Local machine learning interview practice for classification and regression. Phase 0 provides a Next.js landing page, a Django JSON service marker and development infrastructure. Assessments and Admin are planned.

## Start on macOS

Install Node 22, pnpm 10.20.0, uv and Docker with Compose v2. Start Docker. From the repository root run

```sh
make doctor
make bootstrap
make infra-up
make backend
```

In a second terminal run `make frontend`. Visit [Next.js](http://127.0.0.1:3000) and [Django](http://127.0.0.1:8000). Stop each with Ctrl-C. Run `make infra-down` to stop infrastructure and retain the PostgreSQL volume.

Bootstrap creates a private .env on first use and installs locked dependencies including Python 3.12 through uv. Keep the local credentials off shared networks. No migrations or administrator setup are needed yet.

## Verify

Run `make test lint typecheck` after bootstrap. See [development](docs/local-development.md) and [testing](docs/testing.md).

## Design

Read the [architecture](docs/architecture.md), [schema](docs/database-schema.md), [security boundaries](docs/execution-security.md) and [roadmap](docs/implementation-plan.md). See [authoring](docs/problem-authoring.md) for the planned content workflow.
