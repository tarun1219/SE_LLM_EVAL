import json
import unittest
from collections import Counter

from .fidelity import (
    FILE,
    MODELS,
    OUT,
    PUBLIC,
    check_followup,
    decision,
    modal_stability,
    original,
    score,
)
from .followup import payload, schedule
from .replicate import plan, request


class FollowUpTests(unittest.TestCase):
    def test_ranks(self):
        a = score([9, 4, 1], [1, 4, 9])
        self.assertEqual((a["tau"], a["reversal"], a["top2"]), (-1, 1, 0))
        b = score([7, 5, 1], [3, 3, 3])
        self.assertEqual((b["tau"], b["top1"], b["top2"]), (None, 1 / 3, 2 / 3))
        self.assertEqual(score([7, 5, 1], [2, 3, 2])["top2"], 0.5)
        self.assertEqual(score([7, 5, 1], [3, 3, 1])["top1"], 0.5)
        with self.assertRaises(ValueError):
            score([2, 2], [3, 1])

    def test_human_subset(self):
        # Three draws of two from two As and one B. One AA and two AB.
        self.assertAlmostEqual(modal_stability([2, 1], 2), 2 / 3)
        self.assertEqual(modal_stability([3, 2, 1], 6), 1)

    def test_position_null(self):
        item = [
            {"choice": o[0], "raw": "1", "order": o, "stop": "stop"}
            for o in ([1, 2, 3], [2, 3, 1], [3, 1, 2])
        ]
        self.assertEqual(
            decision([2, 1, 0], item)["position_TV"], decision([2, 1, 0], item)["TV"]
        )
        for r in item:
            r["raw"] = str(r["order"].index(1) + 1)
            r["choice"] = 1
        x = decision([3, 0, 0], item)
        self.assertEqual(x["TV"], 0)
        self.assertAlmostEqual(x["position_TV"], 2 / 3)

    def test_external_reference(self):
        ref = json.loads(PUBLIC.read_text())
        self.assertEqual(ref["rows"], 65437)
        self.assertEqual(len(ref["items"]), 12)
        self.assertEqual(sum(ref["items"]["AISelect"]["counts"]), 60907)
        # Cross-checked against the 2024 AI and Professional Developers reports.
        reported = {
            "AIAcc": 37302,
            "AIComplex": 37021,
            "TimeSearching": 28911,
            "TimeAnswering": 28844,
            "ProfessionalCloud": 28491,
        }
        for name, n in reported.items():
            self.assertEqual(sum(ref["items"][name]["counts"]), n)
        for m in MODELS:
            tasks = list(schedule(m))
            for key, item in ref["items"].items():
                self.assertEqual(len(item["counts"]), len(item["answers"]))
                orders = [o for q, r, o, s in tasks if q == key]
                self.assertEqual(len(orders), 15)
                for pos in zip(*orders):
                    self.assertEqual(
                        set(Counter(pos).values()), {15 // len(item["answers"])}
                    )
                req = payload(m, key, "public", orders[0], 4000)
                self.assertTrue(all(a in req["prompt"] for a in item["answers"]))

    def test_pairing(self):
        old = list(map(json.loads, FILE.read_text().splitlines()))
        new = list(map(json.loads, OUT.read_text().splitlines()))
        check_followup(new, old)
        self.assertEqual(len(new), 2736)
        with self.assertRaises(ValueError):
            check_followup(new[:-1], old)
        neutral = {(q, s): o for q, r, o, s in plan() if r == "neutral"}
        for m in MODELS:
            for q, r, o, s in schedule(m):
                if r == "public":
                    continue
                a = neutral[q, s]
                self.assertEqual(o, a[1:] + a[:1] if r == "shift" else a)
                if r == "shift":
                    self.assertEqual(
                        payload(m, q, r, o, s), request(m, q, "neutral", o, s)
                    )

    def test_archived_top_choice(self):
        rows = list(map(json.loads, FILE.read_text().splitlines()))
        results = Counter()
        for m in MODELS:
            for role in ("neutral", "child", "engineer"):
                for q, h in original().items():
                    c = Counter(
                        r["choice"]
                        for r in rows
                        if r["model"] == m and r["role"] == role and r["q"] == q
                    )
                    results[score(h, [c[i + 1] for i in range(len(h))])["result"]] += 1
        self.assertEqual(results, {"hit": 47, "tie": 15, "miss": 73})
