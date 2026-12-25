import pandas as pd

train = pd.read_csv("data/train.csv")
test = pd.read_csv("data/test.csv")
submission = test[["property_id"]].copy()
submission["prediction"] = train["sale_price"].mean()
submission.to_csv("output/predictions.csv", index=False)
