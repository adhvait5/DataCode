# Authoring a problem

Run `make seed` after migrations. This runs reviewed local generators, checks SHA-256 pins and imports each draft in a separate transaction. It preserves existing edits. A changed seed definition requires a new revision. Use `make validate-problems` to check stored files, dictionary roles, non-null fields and scoring configuration without regenerating data.

## Seeds

Both examples use Python 3.12 with a fixed seed, 1,000 training rows and 250 disjoint test rows. Churn predicts next-month cancellation using contract and support history. Housing estimates USD prices using size, age, location and bedrooms. Thresholds are provisional until benchmarks run.

Under problem_bank/{classification,regression}/slug/v1 use JSON syntax in problem.yaml and data_dictionary.yaml. The loader reads the ordered dictionary with ID first, features next and target last. Each value contains type, description and optional nullable flag. Include description.md, starter.py and a reviewed generate.py implementing row(rng). Only the maintainer generation script runs this code. Never put submitted scripts here.

For new revisions run make generate-datasets, inspect the generated CSVs and independently record SHA-256 hashes keyed by filename in checksums.json. Generation will report missing or stale pins until they match. Keep generated CSVs ignored. Never mount problem_bank or storage/private into candidate containers.

## Admin uploads

Create dataset metadata, then upload four UTF-8 CSV files in Dataset versions. Maximum 5 MB and 50,000 rows per file. Use distinct ID, target and prediction column names. Training contains the target and testing omits it. IDs must be unique and nonblank. Labels require ID and target. The sample requires ID and a constant prediction. Both must cover exactly the test IDs.

Fill in column roles and descriptions, then select the dataset validation action. Create a draft problem version and scoring configuration. Run the problem validation action. Use Copy into a new draft revision to preserve history. This shares the dataset revision and copies scoring rules. Create a separate dataset version for data changes. Only use trusted uploads. Validation cannot detect every semantic feature leak.
