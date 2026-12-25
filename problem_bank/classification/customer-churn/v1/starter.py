import pandas as pd

train = pd.read_csv("data/train.csv")
test = pd.read_csv("data/test.csv")
features = test.drop(columns=["customer_id"]).columns
X, y = train[features], train["churn"]

# Replace the constant with model predictions for test[features].
submission = test[["customer_id"]].copy()
submission["prediction"] = 0.5
submission.to_csv("output/predictions.csv", index=False)
