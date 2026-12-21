# Planned grading contract

Run permits exploration without predictions. Submit requires CSV with identifier and prediction columns. Check size, schema, exact ID set and uniqueness, align by ID and reject nonfinite values. Require binary labels for accuracy and F1, probabilities in [0,1] for ROC-AUC and log loss, and numeric regression outputs.

Minimize log loss, MAE, MSE and RMSE. Maximize accuracy, F1, ROC-AUC and R². Accept equality at full precision. Show rounded native scores alongside baseline and reference from the same revision. Reference scores are not ceilings.
