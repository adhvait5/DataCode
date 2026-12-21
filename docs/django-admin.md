# Planned staff workflow

Create a separate staff superuser. Edit draft descriptions, categories, difficulty, datasets, dictionary columns, resource limits and scoring rules. Queue validation and both benchmarks. Require valid checksums, successful runs and a passing reference score before publishing. Retire the prior version in the same transaction. Clone published content to edit. Keep submission code escaped and results read-only.

## Phase 1 availability

Use make createsuperuser and sign in at /admin/. Create dataset metadata, a dataset version and dictionary columns before linking a problem draft. Only use trusted development fixtures. File validation is deferred to Phase 2. Private uploads have no download URL. Status, benchmark scores and execution history are read-only. Publication, benchmark execution and cloning are future operations.
