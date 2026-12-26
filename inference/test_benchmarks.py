"""Independent checks of the experimental design, counts, and analytic baselines."""

import csv
import json
import math
import unittest
from collections import Counter
from itertools import product

from .benchmarks import (
    FILE,
    ITEMS,
    MODELS,
    ROLES,
    ROOT,
    SEEDS,
    N,
    expected,
    fixed_position,
    load_human,
    plan,
    validate,
)
from .reanalyse import QUESTIONNAIRE, question
from .replicate import request


class ReplicationTests(unittest.TestCase):
    def test_binomial_against_enumeration(self):
        p = [0.2, 0.3, 0.5]
        for r in ([1 / 3] * 3, [0, 0, 1], p):
            h = tv = 0.0
            for xs in product(range(3), repeat=4):
                w = math.prod(r[i] for i in xs)
                for i in range(3):
                    f = xs.count(i) / 4
                    tv += w * abs(f - p[i]) / 2
                    if f:
                        h -= w * f * math.log2(f)
            a, b = expected(p, r, 4)
            self.assertAlmostEqual(h, a)
            self.assertAlmostEqual(tv, b)

    def test_schedule(self):
        jobs = list(plan())
        self.assertEqual(len(jobs), len(ROLES) * len(ITEMS) * N)
        for q in ITEMS:
            d = len(QUESTIONNAIRE[q - 1]["answers"])
            reference = None
            for role in ROLES:
                m = {s: order for i, r, order, s in jobs if i == q and r == role}
                self.assertEqual(sorted(m), SEEDS)
                if reference is not None:
                    self.assertEqual(reference, m)
                reference = m
                for order in m.values():
                    self.assertEqual(sorted(order), list(range(1, d + 1)))
                for pos in range(d):
                    counts = Counter(order[pos] for order in m.values())
                    self.assertEqual(len(counts), d)
                    self.assertLessEqual(max(counts.values()) - min(counts.values()), 1)
                for seed, order in m.items():
                    req = request(MODELS[0], q, role, order, seed)
                    self.assertEqual(req["format"]["enum"], list(range(1, d + 1)))
                    for j, k in enumerate(order, 1):
                        self.assertIn(
                            f"{j}. " + QUESTIONNAIRE[q - 1]["answers"][f"option_{k}"],
                            req["prompt"],
                        )

    def test_record_integrity(self):
        with FILE.open() as f:
            rows = [json.loads(line) for line in f]
        panels = validate(rows, MODELS)
        self.assertEqual(len(panels), 9 * len(ROLES) * len(MODELS))
        self.assertTrue({r["stop"] for r in rows} <= {"stop", "length"})
        for bad in (rows[:-1], rows + [rows[0]], [dict(rows[0], choice=0)] + rows[1:]):
            with self.assertRaises(ValueError):
                validate(bad, MODELS)

    def test_position_reference(self):
        rows = fixed_position(load_human())
        self.assertEqual(len(rows), 9)
        self.assertAlmostEqual(sum(r["TV"] for r in rows) / 9, 0.30209339774557165)

    def test_analyzed_denominators(self):
        h = load_human()
        self.assertEqual(
            [sum(c.values()) for q, c in sorted(h.items())],
            [45 if q == 6 else 46 for q in range(1, 13)],
        )
        with (ROOT / "Datasets/survey_responses.csv").open() as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, ["Question", "Option", "Count"])
            by_item = Counter()
            for row in reader:
                by_item[question(row["Question"])] += int(row["Count"])
        self.assertEqual(by_item, {q: 46 for q in h})

    def test_holdout_against_record_splits(self):
        from itertools import combinations
        from statistics import mean

        from .holdout import evaluate

        records = [0, 0, 0, 1, 1, 2]
        pairs = list(combinations(range(6), 2))
        expected_scores = []
        for pair in pairs:
            test = Counter(records[i] for i in pair)
            train = Counter(records[i] for i in range(6) if i not in pair)
            modes = [i for i in train if train[i] == max(train.values())]

            def tv(xs, test=test):
                return sum(abs(xs.count(i) / 4 - test[i] / 2) for i in range(3)) / 2

            expected_scores.append(
                {
                    "Training mode": mean(tv([i] * 4) for i in modes),
                    "Training histogram": tv(list(train.elements())),
                    "Uniform": mean(tv(x) for x in product(range(3), repeat=4)),
                    "Fixed": tv([0, 0, 1, 2]),
                }
            )
        actual = evaluate([3, 2, 1], {"Fixed": [2, 1, 1]}, n=4)
        for k, v in actual.items():
            self.assertAlmostEqual(v, mean(r[k] for r in expected_scores))
