# HTTP contracts

GET / identifies Django. GET /health/ checks liveness. GET /ready/ probes PostgreSQL and Redis with HTTP 503 for unavailable dependencies. /admin/ requires staff credentials.

## Phase 2 read-only routes

Only published, unarchived problems with scoring configuration appear. Drafts and retired versions return 404.

- GET /api/v1/categories/ lists categories with visible problems.
- GET /api/v1/problems/?difficulty=easy&category=classification&search=churn&page=1 returns count, next, previous and results. Pages contain up to 20 items. The id identifies the problem revision.
- GET /api/v1/problems/{slug}/ includes instructions, starter code, resource limits and evaluation rules.

Under /api/v1/problems/{slug}/dataset/ use the root for version, counts and column names. GET dictionary/ returns ordered column definitions. GET preview/?file=test.csv returns columns and the first ten rows as strings. The default is train.csv. GET files/{name}/ downloads a verified CSV attachment. Only train.csv, test.csv and sample_submission.csv are allowed. Missing, altered and unknown files return 404.

## Phase 5 local practice

GET /api/v1/csrf/ sets the CSRF cookie. Retain the cookie and send the returned csrfToken as X-CSRFToken with a same-origin JSON POST to /api/v1/submissions/. Use a published revision UUID from the catalog. The server selects the local non-staff practice identity, independent of any Admin session.

```json
{
  "problem_version": "00000000-0000-0000-0000-000000000001",
  "mode": "RUN",
  "source_code": "print('hello')"
}
```

Source must be nonblank and at most 64 KiB UTF-8. RUN permits exploration without predictions and never updates progress. SUBMIT requires output/predictions.csv. HTTP 202 includes the job id and current state. Expect 400 for invalid fields, 403 for missing CSRF, 404 for unavailable revisions and 503 with a persisted job when dispatch fails.

Poll GET /api/v1/submissions/{id}/ until completed_at is populated. QUEUED, RUNNING and EVALUATING are intermediate. Terminal states are COMPLETED, RUNTIME_ERROR, TIME_LIMIT_EXCEEDED, MEMORY_LIMIT_EXCEEDED, INVALID_PREDICTIONS and SYSTEM_ERROR. Responses include bounded stdout and stderr, error_message, timestamps and execution_time_ms. Render logs as plain text. Only successfully scored official submissions include a non-null evaluation with metric, score, verdict, acceptance_threshold, baseline_score, reference_score and evaluator_version. A BELOW_THRESHOLD verdict still completes successfully.

GET /api/v1/progress/ lists practice attempts by revision, newest activity first. Each record includes problem_version, status, attempt_count, best_score, best_submission, first_solved_at and last_attempted_at. Official candidate failures count as attempts. Infrastructure failures and Run Code do not. A worse score cannot undo a solve.
