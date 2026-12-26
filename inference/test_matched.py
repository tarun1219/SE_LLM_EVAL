"""Reference and edge-case checks for the matched-question analysis."""

import itertools
import unittest
from statistics import mean

from .matched import (
    CUTS,
    TYPES,
    blocks,
    compare,
    intervals,
    loss_reference,
    report,
    study,
)


class MatchedTests(unittest.TestCase):
    def test_joint_tail_against_direct_enumeration(self):
        # Multiple missed options can cross a threshold together.
        people = [0] * 6 + [1] * 2 + [2, 3]
        expected = loss_reference((6, 2, 1, 1), 4)
        lost = [
            sum(x not in draw for x in people)
            for draw in itertools.combinations(people, 4)
        ]
        for t in CUTS:
            self.assertAlmostEqual(
                mean(10 * x >= t for x in lost), expected[f"human_{t}"]
            )

    def test_distinct_weightings_and_no_hit(self):
        a = {
            "hits": 3,
            "omitted_hits": 2,
            "conditional": 0.2,
            "human_hit": 0.5,
            "human_both": 0.1,
        }
        b = {
            "hits": 1,
            "omitted_hits": 0,
            "conditional": 0.5,
            "human_hit": 0.2,
            "human_both": 0.1,
        }
        z = dict(b, hits=0)
        c = compare([a, b, z])
        self.assertAlmostEqual(c["synthetic"], 0.5)
        self.assertAlmostEqual(c["natural"], 0.3 / 0.9)
        self.assertAlmostEqual(c["matched"], 1.1 / 4)
        self.assertAlmostEqual(c["equal_gap"], 1 / 3 - 0.35)
        self.assertIsNone(compare([z])["matched_gap"])
        null = intervals([z], 20)
        self.assertEqual(null["no_hits"], 20)
        self.assertIsNone(null["equal_high"])
        result = intervals([b, z], 100)
        self.assertGreater(result["no_hits"], 0)
        self.assertEqual(result["matched_low"], -0.5)
        self.assertEqual(result["matched_high"], -0.5)

    def test_reference_reweighted_at_cell_level(self):
        for source, start, hits, lost, eligible in [
            ("Local", 2000, 14, 5, 8),
            ("Public", 4000, 16, 4, 7),
            ("Local", 2015, 12, 7, 7),
        ]:
            rows = study(source, start)
            full = report(rows, True)
            self.assertEqual(
                (full["hits"], full["omitted_hits"], full["eligible_items"]),
                (hits, lost, eligible),
            )
            self.assertAlmostEqual(
                full["matched"],
                mean(r["human_both"] / r["human_hit"] for r in rows if r["mode_hit"]),
            )
            self.assertLess(full["matched_low"], 0)
            self.assertGreater(full["matched_high"], 0)
            for model in {r["model"] for r in rows}:
                remaining = [r for r in rows if r["model"] != model]
                self.assertTrue(all(x["models"] == 4 for x in blocks(remaining)))
                self.assertEqual(
                    report(remaining)["hits"],
                    hits - sum(r["mode_hit"] for r in rows if r["model"] == model),
                )
            no_mistral = report([r for r in rows if "Mistral" not in r["model"]])
            if start != 2015:
                self.assertEqual(no_mistral["omitted_hits"], 2)
                self.assertEqual(
                    no_mistral["model_20"], 0 if source == "Local" else 5 / 48
                )

    def test_question_partition(self):
        rows = study("Local", 2000) + study("Public", 4000)
        codes = list(itertools.chain.from_iterable(TYPES.values()))
        self.assertCountEqual(codes, {r["item"] for r in rows})
        self.assertEqual(len(rows), 105)
        with self.assertRaises(ValueError):
            study("Public", 2000)
