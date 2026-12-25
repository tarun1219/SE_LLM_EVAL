"""Rebuild item marginals from Stack Overflow Developer Survey 2024 (ODbL)."""

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from .reanalyse import ROOT

SOURCE = "https://github.com/StackExchange/Survey/tree/main/packages/archive/2024"
SHA = "7f2c2dbf6989d00b80a7351de4bb3af4b52b21cc52d5c947891bbc4f4e5cbe49"
PUBLIC = ROOT / "results/stackoverflow_2024.json"


def extract(data, schema):
    if (
        hashlib.sha256(Path(schema).read_bytes()).hexdigest()
        != "d9c03fd43949dd9b0fea4847894c4011a6fe3c4390d5d8c48e078a8bfe623833"
    ):
        raise ValueError("Unexpected schema.csv version")
    if hashlib.sha256(Path(data).read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected results.csv version")
    with open(schema, encoding="utf-8-sig") as f:
        fields = {
            r["qname"]: r["question"].strip().rstrip(" *")
            for r in csv.DictReader(f)
            if r["selector"] == "SAVR" and r["qname"] != "MainBranch"
        }
    counts = {k: Counter() for k in fields}
    with open(data, encoding="utf-8-sig") as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            for k, c in counts.items():
                if row.get(k) not in (None, "", "NA"):
                    c[row[k]] += 1
    items = {
        k: {
            "question": fields[k],
            "answers": sorted(c),
            "counts": [c[a] for a in sorted(c)],
        }
        for k, c in counts.items()
        if 3 <= len(c) <= 5
    }
    return {
        "source": SOURCE,
        "sha256": SHA,
        "license": "Open Database License 1.0",
        "rows": i,
        "items": items,
    }


if __name__ == "__main__":
    PUBLIC.write_text(
        json.dumps(extract(*sys.argv[1:]), indent=2, ensure_ascii=False) + "\n"
    )
