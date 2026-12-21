# Proposed PostgreSQL schema

UUID primary keys and timezone-aware timestamps throughout. Protect historical foreign keys from deletion.

| App | Relations and constraints |
|---|---|
| users | User extends AbstractUser with unique username. Create in users.0001 before dependent migrations. |
| problems | Category and Problem have unique slugs and a many-to-many relationship. Problem stores title, difficulty and archive flag. ProblemVersion uniquely pairs problem and revision, references DatasetVersion and stores task, Markdown, starter code, limits, hash and publication time. Partial unique index allows one published revision per problem. |
| datasets | Dataset records source, license and slug. DatasetVersion uniquely pairs dataset and revision, records public train/test/sample and private labels, ID/target/prediction names, counts, seed and hashes. DatasetColumn is unique by version and name with role, type, description, nullability and order. |
| submissions | Submission links user and problem version with mode, code, language, task ID, runtime digest, status, bounded logs, error, timing and peak memory. Index user and descending creation time plus status and start time for recovery. |
| evaluations | EvaluationConfig is unique per problem version with metric, direction, prediction type, threshold and parameters. Benchmark is unique per version and kind with private source, hash, model, runtime digest and score. EvaluationResult is unique per official submission with score, verdict, metric, threshold, benchmark snapshots and evaluator version. |
| progress | UserProgress uniquely pairs user and problem version with attempts, best submission and score, status, first solved and last attempted timestamps. Rebuild from official history. |

Use positive version and resource constraints. Lock affected rows when publishing or updating best scores. A lower-performing attempt never clears solved status.
