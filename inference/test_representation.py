import itertools
import unittest
from statistics import mean

from .representation import audit, panels, summarise


class RepresentationTests(unittest.TestCase):
    def test_exact_human_control(self):
        pop = [0, 0, 0, 1, 1, 2]
        h = [3, 2, 1]
        cells = [
            audit(h, [x.count(i) for i in range(3)])[0]
            for x in itertools.combinations(pop, 3)
        ]
        for name in ["coverage", "missing", "recall", "fc70", "fc80", "fc90"]:
            self.assertAlmostEqual(
                mean(x[name] for x in cells), cells[0]["human_" + name]
            )

        self.assertAlmostEqual(
            cells[0]["human_hit"], mean(r["mode_hit"] for r in cells)
        )
        self.assertAlmostEqual(
            cells[0]["human_both"],
            mean(r["mode_hit"] and r["missing"] > 0 for r in cells),
        )
        # A sample of three reverses the 4:3 majority in 13 of 35 subsets.
        self.assertAlmostEqual(audit([4, 3], [2, 1])[0]["human_reversal"], 13 / 35)

    def test_distinctions(self):
        r, _ = audit([6, 3, 1, 0], [5, 0, 0, 0])
        self.assertEqual(r["mode_hit"], 1)
        self.assertAlmostEqual(r["missing"], 0.4)
        self.assertEqual(r["coverage"], 1 / 3)
        self.assertEqual(r["recall"], 0)
        self.assertEqual(r["fc80"], 0)
        self.assertEqual(audit([6, 3, 1], [0, 4, 1])[0]["reversal"], 1)
        r, _ = audit([5, 4, 1], [0, 4, 1])
        self.assertEqual((r["fc70"], r["fc80"], r["fc90"]), (1, 1, 0))
        with self.assertRaises(ValueError):
            audit([2, 1], [4, 0])

    def test_study(self):
        rows = [{**key, **audit(h, c)[0]} for key, h, c in panels()]
        self.assertEqual(len({(r["item"], r["model"]) for r in rows}), 105)
        for name, expected in [
            ("Local", (45, 14, 5, 1, 2)),
            ("Public", (60, 16, 4, 0, 3)),
        ]:
            r = summarise([x for x in rows if x["source"] == name])
            self.assertEqual(
                tuple(r[k] for k in ["n", "hits", "hit_omissions", "fc80", "reversal"]),
                expected,
            )
            self.assertLess(r["lo"], 0)
            self.assertGreater(r["hi"], 0)
