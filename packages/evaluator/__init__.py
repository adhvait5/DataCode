"""Trusted grading of bounded CSV bytes. No execution, persistence or I/O."""

import csv
import io
import math
from dataclasses import dataclass

from .metrics import RULES

VERSION = "1.0.0"
MAX_BYTES = 10 * 1024 * 1024


class InvalidPredictions(ValueError):
    """Safe validation message for the candidate."""


class InvalidConfiguration(ValueError):
    """Trusted input error. Never forward to the candidate."""


@dataclass(frozen=True)
class Result:
    metric: str
    score: float
    verdict: str
    evaluator_version: str = VERSION


def _parse(data, identifier, column, kind, error):
    if not data or len(data) > MAX_BYTES or b"\0" in data:
        raise error("Missing, oversized or invalid CSV.")
    values = {}
    try:
        rows = csv.reader(
            io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True
        )
        if next(rows, None) != [identifier, column]:
            raise error("Expected the ID and value columns in sample order.")
        for row in rows:
            if len(row) != 2:
                raise error("Expected two fields per row.")
            key = row[0].strip()
            if not key or key in values:
                raise error("IDs must be nonblank and unique.")
            try:
                value = float(row[1])
            except ValueError:
                raise error("Expected numeric values.") from None
            if not math.isfinite(value) or "_" in row[1]:
                raise error("Expected finite numeric values.")
            if kind == "BINARY_LABEL" and value not in (0, 1):
                raise error("Expected binary labels.")
            if kind == "PROBABILITY" and not 0 <= value <= 1:
                raise error("Expected probabilities between zero and one.")
            values[key] = value
            if len(values) > 50_000:
                raise error("Too many rows.")
    except (UnicodeError, csv.Error):
        raise error("Malformed UTF-8 CSV.") from None
    if not values:
        raise error("Expected at least one row.")
    return values


def evaluate(
    predictions: bytes,
    labels: bytes,
    *,
    id_column: str,
    target_column: str,
    metric: str,
    acceptance_threshold: float,
    prediction_column: str = "prediction",
) -> Result:
    """Grade one submission against a trusted revision's private labels."""
    columns = (id_column, target_column, prediction_column)
    if len(set(columns)) != 3 or not all(name.strip() for name in columns):
        raise InvalidConfiguration("Invalid column roles.")
    if metric not in RULES or not math.isfinite(acceptance_threshold):
        raise InvalidConfiguration("Invalid metric or threshold.")
    scorer, kind, direction = RULES[metric]
    target_kind = "NUMERIC" if kind == "NUMERIC" else "BINARY_LABEL"
    truth = _parse(labels, id_column, target_column, target_kind, InvalidConfiguration)
    if metric in {"ROC_AUC", "R2"} and len(set(truth.values())) < 2:
        raise InvalidConfiguration("Metric requires varying labels.")
    submitted = _parse(
        predictions, id_column, prediction_column, kind, InvalidPredictions
    )
    if submitted.keys() != truth.keys():
        raise InvalidPredictions("IDs must match the test set exactly.")
    try:
        score = scorer(list(truth.values()), [submitted[key] for key in truth])
    except ArithmeticError:
        raise InvalidPredictions("Score outside numeric range.") from None
    if not math.isfinite(score):
        raise InvalidPredictions("Score outside numeric range.")
    accepted = (
        score >= acceptance_threshold
        if direction == "MAXIMIZE"
        else score <= acceptance_threshold
    )
    return Result(metric, score, "ACCEPTED" if accepted else "BELOW_THRESHOLD")
