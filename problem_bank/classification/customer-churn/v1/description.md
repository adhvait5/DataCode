## Task

Estimate the probability of churn between 0 and 1. ROC-AUC rewards ranking future cancellations ahead of retained customers.

Use `data/train.csv` to fit your model. Hold out part of training to measure performance before submission. Handle missing values and categorical features using transformations learned on training rows.

## Submission

Write `output/predictions.csv` with columns `customer_id,prediction`. Include each identifier from `data/test.csv` exactly once. See `data/sample_submission.csv` for the format.
