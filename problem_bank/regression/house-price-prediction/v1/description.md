## Task

Predict each sale price in USD. Lower root mean squared error is better. Large errors have more influence.

Use `data/train.csv` to fit your model. Hold out part of training to measure performance before submission. Handle missing values and categorical features using transformations learned on training rows.

## Submission

Write `output/predictions.csv` with columns `property_id,prediction`. Include each identifier from `data/test.csv` exactly once. See `data/sample_submission.csv` for the format.
