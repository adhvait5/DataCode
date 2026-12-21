# Planned seed format

Under problem_bank/{classification,regression}/slug/v1 include problem.yaml, description.md, data_dictionary.yaml, starter.py, generate.py, baseline.py, reference.py and checksums.json. Run only reviewed repository generators with fixed seeds and locked dependencies. Record generator revision, seed, split and hashes.

Validate feature agreement, unique IDs, exact test-label alignment and target absence from test. Import train.csv, test.csv and sample_submission.csv into storage/public and labels and benchmark sources into storage/private. Reimport identical hashes as a no-op. Require a new revision for conflicts.
