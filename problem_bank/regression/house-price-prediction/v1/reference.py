import pandas as pd
from sklearn.linear_model import LinearRegression

train = pd.read_csv("data/train.csv")
test = pd.read_csv("data/test.csv")
median = train["age"].median()


def features(frame):
    # Price per square foot varies by zone.
    zones = pd.get_dummies(frame["zone"], dtype=float)
    result = zones.mul(frame["area"], axis=0)
    result["age"] = frame["age"].fillna(median).clip(upper=50)
    result["bedrooms"] = frame["bedrooms"]
    return result


x = features(train)
model = LinearRegression().fit(x, train["sale_price"])
submission = test[["property_id"]].copy()
submission["prediction"] = model.predict(
    features(test).reindex(columns=x.columns, fill_value=0)
)
submission.to_csv("output/predictions.csv", index=False)
