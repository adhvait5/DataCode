import pandas as pd
from sklearn.linear_model import LogisticRegression

train = pd.read_csv("data/train.csv")
test = pd.read_csv("data/test.csv")
median = train["monthly_charges"].median()


def features(frame):
    return pd.DataFrame(
        {
            "new_customer": frame["tenure"] < 12,
            "monthly": frame["contract"] == "monthly",
            "tickets": frame["tickets"],
            "high_bill": frame["monthly_charges"].fillna(median) > 85,
        }
    )


model = LogisticRegression(max_iter=500).fit(features(train), train["churn"])
submission = test[["customer_id"]].copy()
submission["prediction"] = model.predict_proba(features(test))[:, 1]
submission.to_csv("output/predictions.csv", index=False)
