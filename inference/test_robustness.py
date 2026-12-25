import csv
import unittest
from statistics import mean

from .robustness import (
    FILE,
    NAMES,
    PUBLIC_ITEMS,
    STRATA,
    aggregate,
    beats,
    draws,
    inputs,
    interval,
    omissions,
)


class RobustnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panels = inputs()
        cls.rows = omissions(cls.panels)

    def test_partition(self):
        self.assertEqual(len(set(PUBLIC_ITEMS)), 12)
        self.assertEqual(sum(map(len, STRATA.values())), 12)
        self.assertEqual(len(self.panels), 21 * 5)

    def test_independent_cross_check(self):
        with (FILE.parent / "decision_items.csv").open() as f:
            raw = [r for r in csv.DictReader(f) if r["source"] == "external"]
        for row in self.rows:
            excluded = STRATA.get(row["omitted"], [row["omitted"]])
            subset = [r for r in raw if r["q"] not in excluded]
            self.assertEqual(len(subset), row["n"] * 5)
            for model in NAMES:
                # In the public design always-first produces the uniform distribution.
                values = []
                for r in subset:
                    if r["model"] != model:
                        continue
                    h = list(map(int, r["human"].split()))
                    tv = sum(abs(x / sum(h) - 1 / len(h)) for x in h) / 2
                    values.append(float(r["TV"]) - tv)
                self.assertAlmostEqual(mean(values), row[model], delta=1e-6)

    def test_deletions(self):
        items = [r for r in self.rows if r["unit"] == "item"]
        self.assertEqual(len(items), 12)
        self.assertEqual({r["wins"] for r in items}, {0, 1, 2})
        self.assertEqual(
            [sum(beats(r[m]) for r in items) for m in NAMES], [0, 9, 0, 6, 0]
        )
        self.assertEqual(len(self.rows), 18)
        self.assertFalse(beats(0.0))

    def test_aggregate(self):
        a = aggregate(self.panels, PUBLIC_ITEMS)
        self.assertAlmostEqual(a["top1"], 0.3533333333333333)
        self.assertAlmostEqual(a["gap"], a["tv"] - a["first"])
        self.assertAlmostEqual(a["chance"], 5 / 18)

    def test_resample(self):
        ix = draws(9, 956, 400)
        self.assertEqual(ix, draws(9, 956, 400))
        self.assertEqual(interval([1] * 9, ix), (1, 1, 1))
        self.assertEqual(interval([1, 3], [[0]] * 20 + [[1]] * 20), (2, 1, 3))
