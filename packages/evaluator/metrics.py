"""Native scores for validated, ID-aligned observations."""

from itertools import groupby
from math import fsum, log, log1p, sqrt
from sys import float_info


def accuracy(y, p):
    return sum(a == b for a, b in zip(y, p)) / len(y)


def f1(y, p):
    positives = sum(y) + sum(p)
    return 2 * sum(a * b for a, b in zip(y, p)) / positives if positives else 0.0


def roc_auc(y, p):
    # Count correctly ordered positive-negative pairs, giving ties half credit.
    negatives = 0
    wins = 0.0
    for _, group in groupby(sorted(zip(p, y)), key=lambda pair: pair[0]):
        labels = [label for _, label in group]
        positive = sum(labels)
        negative = len(labels) - positive
        wins += positive * (negatives + negative / 2)
        negatives += negative
    return wins / (negatives * (len(y) - negatives))


def log_loss(y, p):
    eps = float_info.epsilon
    clipped = (min(max(v, eps), 1 - eps) for v in p)
    return -fsum(log(v) if a else log1p(-v) for a, v in zip(y, clipped)) / len(y)


def mae(y, p):
    return fsum(abs(a - b) for a, b in zip(y, p)) / len(y)


def mse(y, p):
    return fsum((a - b) ** 2 for a, b in zip(y, p)) / len(y)


def rmse(y, p):
    return sqrt(mse(y, p))


def r2(y, p):
    mean = fsum(y) / len(y)
    return 1 - mse(y, p) / mse(y, [mean] * len(y))


# Metric name -> scoring function, prediction type, direction.
RULES = {
    "ACCURACY": (accuracy, "BINARY_LABEL", "MAXIMIZE"),
    "F1": (f1, "BINARY_LABEL", "MAXIMIZE"),
    "ROC_AUC": (roc_auc, "PROBABILITY", "MAXIMIZE"),
    "LOG_LOSS": (log_loss, "PROBABILITY", "MINIMIZE"),
    "MAE": (mae, "NUMERIC", "MINIMIZE"),
    "MSE": (mse, "NUMERIC", "MINIMIZE"),
    "RMSE": (rmse, "NUMERIC", "MINIMIZE"),
    "R2": (r2, "NUMERIC", "MAXIMIZE"),
}
