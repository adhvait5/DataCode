# Grading contract

Run permits exploration without predictions. Submit requires CSV with identifier and prediction columns. Check size, schema, exact ID set and uniqueness, align by ID and reject nonfinite values. Require binary labels for accuracy and F1, probabilities in [0,1] for ROC-AUC and log loss, and numeric regression outputs.

Minimize log loss, MAE, MSE and RMSE. Maximize accuracy, F1, ROC-AUC and R². Accept equality at full precision. Show rounded native scores alongside baseline and reference from the same revision. Reference scores are not ceilings.

## Phase 3 Python interface

From the repository root, trusted callers pass bytes from the same revision. The evaluator uses only the Python standard library. It never opens files or runs code.

```python
from packages.evaluator import evaluate

result = evaluate(
    predictions_csv, private_labels_csv,
    id_column="customer_id", target_column="churn",
    prediction_column="prediction", metric="ROC_AUC",
    acceptance_threshold=0.7,
)
```

Each input must be UTF-8 (optional BOM), at most 10 MiB and 50,000 data rows. Headers must match the configured ID then prediction or target name exactly. IDs are strings with surrounding whitespace removed. Leading zeros matter. Private label IDs must already match the revision's test set, as checked by dataset validation.

The immutable result contains metric, score, verdict (ACCEPTED or BELOW_THRESHOLD) and evaluator_version. Only InvalidPredictions messages are suitable for candidates. Treat InvalidConfiguration as an internal failure. Never send labels, source files, exception tracebacks or per-row comparisons to clients.

| Metric | Output | Direction | Convention |
|---|---|---|---|
| ACCURACY, F1 | Binary label | Maximize | F1 uses class 1 and returns zero for no positives |
| ROC_AUC | Probability | Maximize | Ties receive half credit, both classes required |
| LOG_LOSS | Probability | Minimize | Natural logarithm, clipped at float64 epsilon and its complement |
| MAE, MSE, RMSE | Numeric | Minimize | Unweighted mean over test rows |
| R2 | Numeric | Maximize | Requires varying targets, negative scores allowed |

Each seeded v1 folder contains private baseline.py and reference.py sources. Both baselines predict the training target mean. Churn uses logistic regression for its reference and housing uses linear regression with zone-specific area features. Phase 4 tests run each reviewed source separately as solution.py with public inputs only. Phase 5 will record scores, compare revisions' own benchmarks and validate thresholds before publication.
