import pandas as pd

train = pd.read_csv("data/train.csv")
test = pd.read_csv("data/test.csv")
features = test.drop(columns=["property_id"]).columns
X, y = train[features], train["sale_price"]

# Replace the constant with model predictions for test[features].
submission = test[["property_id"]].copy()
submission["prediction"] = 350000
submission.to_csv("output/predictions.csv", index=False)
