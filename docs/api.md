# HTTP contracts

GET / identifies Django. GET /health/ checks liveness. GET /ready/ probes PostgreSQL and Redis with HTTP 503 for unavailable dependencies. /admin/ requires staff credentials.

## Phase 2 read-only routes

Only published, unarchived problems with scoring configuration appear. Drafts and retired versions return 404. The two seed drafts leave the catalog empty until Phase 5.

- GET /api/v1/categories/ lists categories with visible problems.
- GET /api/v1/problems/?difficulty=easy&category=classification&search=churn&page=1 returns count, next, previous and results. Pages contain up to 20 items. The id identifies the problem revision.
- GET /api/v1/problems/{slug}/ includes instructions, starter code, resource limits and evaluation rules.

Under /api/v1/problems/{slug}/dataset/ use the root for version, counts and column names. GET dictionary/ returns ordered column definitions. GET preview/?file=test.csv returns columns and the first ten rows as strings. The default is train.csv. GET files/{name}/ downloads a verified CSV attachment. Only train.csv, test.csv and sample_submission.csv are allowed. Missing, altered and unknown files return 404.

Execution, benchmark comparison and progress APIs are deferred.
