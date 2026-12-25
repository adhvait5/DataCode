"""Maintainer tool. Review local generators before regenerating checksum pins."""

import csv
import io
import json
from hashlib import sha256
from pathlib import Path
from random import Random
from runpy import run_path


def generate(folder):
    config = json.loads((folder / "problem.yaml").read_text())
    columns = list(json.loads((folder / "data_dictionary.yaml").read_text()))
    rng = Random(config["seed"])
    row = run_path(str(folder / "generate.py"))["row"]
    records = [[10001 + i, *row(rng)] for i in range(1250)]
    train, test = records[:1000], records[1000:]
    hashes = {}
    for name, header, rows in [
        ("train", columns, train),
        ("test", columns[:-1], [r[:-1] for r in test]),
        ("labels", [columns[0], columns[-1]], [[r[0], r[-1]] for r in test]),
        (
            "sample_submission",
            [columns[0], "prediction"],
            [[r[0], config["placeholder"]] for r in test],
        ),
    ]:
        output = io.StringIO()
        csv.writer(output, lineterminator="\n").writerows([header, *rows])
        content = output.getvalue().encode()
        (folder / f"{name}.csv").write_bytes(content)
        hashes[f"{name}.csv"] = sha256(content).hexdigest()
    if hashes != json.loads((folder / "checksums.json").read_text()):
        raise ValueError(f"Dataset drift in {folder}")


if __name__ == "__main__":
    for manifest in Path("problem_bank").glob("*/*/v*/problem.yaml"):
        generate(manifest.parent)
