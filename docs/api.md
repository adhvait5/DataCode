# HTTP contracts

Currently GET / on Django returns {"service":"DataCode"}. GET /health/ checks liveness. GET /ready/ tests PostgreSQL and Redis and returns 503 on dependency failure. /admin/ requires staff credentials. Future candidate routes use /api/v1/ and trailing slashes.

GET problems/ accepts difficulty, category and status. GET problems/{slug}/ returns the published revision, starter code and metric. Child routes dataset/preview/, dataset/dictionary/, dataset/files/{name}/ and benchmarks/ expose approved public fields only.

POST runs/ or submissions/ with problem_version_id and source_code returns 202 with id and status. Poll GET runs/{id}/ or submissions/{id}/ every two seconds until terminal. Reject stale revisions and oversized code. Scope all reads to the practice user. Paginate GET submissions/ and summarize official attempts under progress/.
