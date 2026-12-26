import unittest
from itertools import combinations
from statistics import mean

from .screening import hit, losses, panels, reference, screen, summary


class ScreeningTests(unittest.TestCase):
    def test_exact_conditional(self):
        h = (6, 3, 1)
        subsets = [
            tuple(x.count(i) for i in range(3))
            for x in combinations([0] * 6 + [1] * 3 + [2], 5)
        ]
        valid = [losses(h, c) for c in subsets if hit(h, c)]
        for x, y in zip(reference(h, 5), zip(*valid), strict=True):
            self.assertAlmostEqual(x, mean(y))
        self.assertIsNone(summary([])["modelmean"])
        self.assertEqual(losses(h, [3, 2, 0]), [0.1, 1, 1, 0, 0])

    def test_ties(self):
        self.assertFalse(hit([5, 3, 2], [4, 4, 0]))
        self.assertEqual(screen([5, 3, 2], [4, 4, 0], "1", set())["lost"], 0.2)
        self.assertEqual(screen([5, 3, 2], [8, 0, 0], "2", set())["options"], 3)

    def test_primary(self):
        rows = list(panels())
        hits = [(k, losses(h, c)) for k, h, c in rows if hit(h, c)]
        self.assertEqual(len(hits), 30)
        self.assertEqual(
            [sum(x[i] for _, x in hits) for i in range(1, 5)], [7, 3, 1, 1]
        )
        self.assertEqual([k["item"] for k, x in hits if x[-1]], ["AISelect"])
        for k, h, c in rows:
            union = {
                i
                for b, _, v in rows
                if b["item"] == k["item"]
                for i, x in enumerate(v)
                if x
            }
            self.assertEqual(screen(h, c, "Union", union), screen(h, c, "All", union))
            self.assertEqual(screen(h, c, "Observed", union)["lost"], losses(h, c)[0])
