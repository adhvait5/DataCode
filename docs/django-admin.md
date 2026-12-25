# Staff workflow

Create a separate staff superuser. Edit draft descriptions, categories, difficulty, datasets, dictionary columns, resource limits and scoring rules. Queue validation and both benchmarks. Require valid checksums, successful runs and a passing reference score before publishing. Retire the prior version in the same transaction. Clone published content to edit. Keep submission code escaped and results read-only.

## Phase 1 availability

Use make createsuperuser and sign in at /admin/. Create dataset metadata, a dataset version and dictionary columns before linking a problem draft. Only use trusted development fixtures. Phase 2 validates uploads and adds dataset and problem validation actions. Private uploads have no download URL. Status, benchmark scores and execution history are read-only. Draft cloning is available.

For Phase 5, start `make worker`. Add private BASELINE and REFERENCE Python files under Benchmarks for the draft. The two v1 seeds can use their bundled sources when neither upload exists. Select **Validate benchmarks and publish draft** under Problem versions. Check worker logs for failures. Both runs must use the same image, the baseline must fall short and the reference must pass. The worker rechecks the draft before committing scores, hashes and publication. Publishing a newer version retires its predecessor. Prior versions retain their own benchmarks and submission history.
