import math
from pathlib import Path
from shutil import copytree

import pytest

from packages.evaluator import (
    MAX_BYTES,
    InvalidConfiguration,
    InvalidPredictions,
    evaluate,
)
from scripts.generate_datasets import generate

LABELS = b"id,y\n01,0\n02,1\n03,1\n04,0\n"
HEADER = b"id,prediction\n"


def grade(data, metric="ACCURACY", threshold=0.5, labels=LABELS):
    return evaluate(
        data,
        labels,
        id_column="id",
        target_column="y",
        metric=metric,
        acceptance_threshold=threshold,
    )


@pytest.mark.parametrize(
    "metric,expected",
    [
        ("ACCURACY", 0.75),
        ("F1", 0.8),
        ("ROC_AUC", 0.75),
        ("MAE", 0.25),
        ("MSE", 0.25),
        ("RMSE", 0.5),
        ("R2", 0),
    ],
)
def test_shuffled_and_tied(metric, expected):
    result = grade(HEADER + b"04,1\n02,1\n01,0\n03,1", metric, expected)
    assert result.score == pytest.approx(expected)
    assert result.verdict == "ACCEPTED"


def test_probabilities():
    values = HEADER + b"01,.1\n02,.8\n03,.6\n04,.3"
    assert grade(values, "ROC_AUC").score == 1
    assert grade(values, "LOG_LOSS").score == pytest.approx(
        -math.log(0.9 * 0.8 * 0.6 * 0.7) / 4
    )
    assert math.isfinite(grade(HEADER + b"01,1\n02,0\n03,0\n04,1", "LOG_LOSS").score)


def test_precision_and_directions():
    data = HEADER + b"01,0\n02,1\n03,0\n04,0"
    assert grade(data, "ACCURACY", 0.75000000001).verdict == "BELOW_THRESHOLD"
    assert grade(data, "RMSE", 0.49999999999).verdict == "BELOW_THRESHOLD"


@pytest.mark.parametrize(
    "data",
    [
        b"",
        HEADER,
        b"x,y\n1,2",
        b"id,prediction,extra\n01,1,2",
        HEADER + b"01,1,2",
        HEADER + b"01",
        HEADER + b"01,1\n 01 ,0",
        HEADER + b" ,1",
        HEADER + b"01,1",
        HEADER + b"1,0\n02,1\n03,1\n04,0",
        HEADER + b'01,"0',
        HEADER + b"01,\xff",
        HEADER + b"01,\x00",
        HEADER + b"01,1\n02,1\n03,1\n04,0\n05,0",
        b"x" * (MAX_BYTES + 1),
    ],
)
def test_bad_csv(data):
    with pytest.raises(InvalidPredictions):
        grade(data)


@pytest.mark.parametrize(
    "metric,value",
    [
        ("ACCURACY", ".1"),
        ("F1", "2"),
        ("ROC_AUC", "1.1"),
        ("LOG_LOSS", "-.1"),
        ("MSE", "NaN"),
        ("MAE", "inf"),
        ("RMSE", "-inf"),
        ("R2", "oops"),
        ("MSE", "1e308"),
        ("MAE", "1_0"),
    ],
)
def test_invalid_values(metric, value):
    with pytest.raises(InvalidPredictions):
        grade(HEADER + f"01,{value}\n02,1\n03,1\n04,0".encode(), metric)


@pytest.mark.parametrize("metric", ["R2", "ROC_AUC", "UNKNOWN"])
def test_undefined(metric):
    with pytest.raises(InvalidConfiguration):
        grade(HEADER + b"01,0", metric, labels=b"id,y\n01,0")


def test_private_errors():
    with pytest.raises(InvalidConfiguration):
        grade(HEADER, labels=b"id,y\n01,private")
    with pytest.raises(InvalidPredictions) as exc:
        grade(HEADER + b"01,1", labels=b"id,y\nprivate,0")
    assert "private" not in str(exc.value)


def test_no_positives():
    assert grade(HEADER + b"01,0", "F1", labels=b"id,y\n01,0").score == 0


@pytest.mark.parametrize(
    "folder,identifier,target,metric",
    [
        ("classification/customer-churn", "customer_id", "churn", "ROC_AUC"),
        ("regression/house-price-prediction", "property_id", "sale_price", "RMSE"),
    ],
)
def test_seed_contract(tmp_path, folder, identifier, target, metric):
    revision = copytree(
        Path(__file__).parents[2] / "problem_bank" / folder / "v1", tmp_path / "draft"
    )
    for name in ("baseline.py", "reference.py"):
        compile((revision / name).read_bytes(), name, "exec")
    generate(revision)
    labels = (revision / "labels.csv").read_bytes()
    result = evaluate(
        (revision / "sample_submission.csv").read_bytes(),
        labels,
        id_column=identifier,
        target_column=target,
        metric=metric,
        acceptance_threshold=0.7 if metric == "ROC_AUC" else 45000,
    )
    assert result.verdict == "BELOW_THRESHOLD"
    perfect = evaluate(
        labels.replace(target.encode(), b"prediction", 1),
        labels,
        id_column=identifier,
        target_column=target,
        metric=metric,
        acceptance_threshold=1 if metric == "ROC_AUC" else 0,
    )
    assert perfect.verdict == "ACCEPTED"


@pytest.mark.parametrize(
    "metric,expected",
    [
        ("MAE", 2.5),
        ("MSE", 12.5),
        ("RMSE", math.sqrt(12.5)),
        ("R2", -1),
    ],
)
def test_regression_scale(metric, expected):
    result = grade(HEADER + b"a,-2\nb,-2", metric, labels=b"id,y\na,-2\nb,3")
    assert result.score == pytest.approx(expected)


def test_row_limit():
    with pytest.raises(InvalidPredictions, match="Too many"):
        grade(HEADER + b"".join(f"{i},1\n".encode() for i in range(50001)))


def test_custom_columns_and_bom():
    result = evaluate(
        b"\xef\xbb\xbfid,p\r\na,0\r\n",
        b"id,y\na,0",
        id_column="id",
        target_column="y",
        prediction_column="p",
        metric="ACCURACY",
        acceptance_threshold=1,
    )
    assert result.score == 1


def test_invalid_rules():
    with pytest.raises(InvalidConfiguration):
        grade(HEADER, threshold=math.nan)
    with pytest.raises(InvalidConfiguration):
        evaluate(
            HEADER,
            LABELS,
            id_column="id",
            target_column="id",
            metric="F1",
            acceptance_threshold=0,
        )
