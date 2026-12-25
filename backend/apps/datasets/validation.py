import csv
import io
import math
from hashlib import sha256

from django.core.exceptions import ValidationError

PUBLIC = {
    "train.csv": "train_file",
    "test.csv": "test_file",
    "sample_submission.csv": "sample_submission_file",
}
FILES = {**PUBLIC, "labels.csv": "hidden_labels_file"}


def require(valid, message):
    if not valid:
        raise ValidationError(message)


def read(field):
    require(bool(field), "Missing dataset file.")
    try:
        if field._committed:
            with field.open("rb") as stream:
                content = stream.read(5_000_001)
        else:
            field.seek(0)
            content = field.read(5_000_001)
            field.seek(0)
    except OSError as exc:
        raise ValidationError("Dataset file unavailable.") from exc
    require(len(content) <= 5_000_000, "Maximum CSV size is 5 MB.")
    return content


def parse(content):
    try:
        text = content.decode("utf-8-sig")
        require("\x00" not in text, "Invalid CSV text.")
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        header = next(reader, [])
        require(
            header and all(header) and len(header) == len(set(header)),
            "Missing or duplicate headers.",
        )
        rows = []
        for row in reader:
            require(
                len(row) == len(header) and len(rows) < 50000,
                "Invalid CSV width or too many rows.",
            )
            rows.append(dict(zip(header, row, strict=True)))
        require(rows, "Empty dataset.")
        return header, rows
    except (UnicodeError, csv.Error) as exc:
        raise ValidationError("Expected UTF-8 CSV.") from exc


def validate(data, task=None, columns=None):
    identifier, target, prediction = (
        data.id_column,
        data.target_column,
        data.prediction_column,
    )
    require(len({identifier, target, prediction}) == 3, "Column roles must differ.")
    hashes = {}
    tables = {}
    for name, attr in FILES.items():
        field = getattr(data, attr)
        require(field.name.lower().endswith(".csv"), "Expected a .csv file.")
        content = read(field)
        hashes[name] = sha256(content).hexdigest()
        header, rows = parse(content)
        require(identifier in header, "Identifier missing.")
        ids = {r[identifier].strip() for r in rows}
        require(
            "" not in ids and len(ids) == len(rows), "Blank or repeated identifiers."
        )
        tables[name] = (header, rows, ids)
    train, rows, train_ids = tables["train.csv"]
    test, _, test_ids = tables["test.csv"]
    require(
        target in train
        and target not in test
        and len(test) > 1
        and set(test) == set(train) - {target},
        "Train/test schema mismatch or leaked target.",
    )
    require(train_ids.isdisjoint(test_ids), "Train and test IDs overlap.")
    for name, column in [("labels.csv", target), ("sample_submission.csv", prediction)]:
        header, values, ids = tables[name]
        require(
            header == [identifier, column] and ids == test_ids,
            "Label or sample schema and IDs must match test.",
        )
        if column == prediction:
            require(
                len({r[column] for r in values}) == 1,
                "Use a constant sample prediction.",
            )
    for group in (rows, tables["labels.csv"][1]):
        try:
            targets = {float(r[target]) for r in group}
        except ValueError as exc:
            raise ValidationError("Targets must be numeric.") from exc
        require(all(map(math.isfinite, targets)), "Invalid targets.")
        if task == "BINARY_CLASSIFICATION":
            require(targets == {0, 1}, "Both binary classes required.")
    if columns is not None:
        roles = {c.name: c.role for c in columns}
        require(
            roles
            == {
                n: (
                    "IDENTIFIER"
                    if n == identifier
                    else "TARGET"
                    if n == target
                    else "FEATURE"
                )
                for n in train
            },
            "Dictionary must describe every column and role.",
        )
        for c in columns:
            if not c.nullable:
                require(
                    all(r[c.name].strip() for r in rows)
                    and (
                        c.name == target
                        or all(r[c.name].strip() for r in tables["test.csv"][1])
                    ),
                    "Unexpected missing values.",
                )
    return {
        "checksums": hashes,
        "train_row_count": len(train_ids),
        "test_row_count": len(test_ids),
    }


def verify(data, task=None):
    result = validate(data, task, list(data.datasetcolumn_set.all()))
    require(
        all(getattr(data, k) == v for k, v in result.items()),
        "Stored checksums or row counts changed.",
    )
