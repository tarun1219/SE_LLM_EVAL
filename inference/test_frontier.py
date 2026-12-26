import unittest

from .frontier import controls, dominates, evaluate, fixed


class TestFrontier(unittest.TestCase):
    def test_balanced(self):
        self.assertEqual(fixed([[15, 0], [0, 15]], 1), [0.5, 0.5])
        self.assertEqual(fixed([[15, 0], [0, 15]], 2), [1, 1])
        self.assertAlmostEqual(fixed([[2, 1], [2, 1]], 2)[1], 5 / 9)
        self.assertAlmostEqual(controls([1, 1], [[15, 0]])["uniform"], 1 - 0.5**15)

    def test_cost(self):
        a = {"options": 3, "support": 1, "draws": 0}
        b = dict(a, draws=15)
        self.assertFalse(dominates(a, b))
        self.assertTrue(dominates(a, b, True))
        self.assertFalse(dominates(b, a, True))

    def test_exhaustive(self):
        for s, complete, n in [
            ("Local", [2, 7, 9, 5, 1], 21),
            ("Public", [1, 8, 10, 5, 1], 25),
        ]:
            rows = evaluate(s, 2000)
            self.assertEqual(len(rows), 94)
            unions = [r for r in rows if r["rule"] == "Observed"]
            self.assertEqual(len({x["models"] for x in unions}), 31)
            self.assertEqual(
                [
                    sum(x["worst"] == 0 for x in unions if x["size"] == k)
                    for k in range(1, 6)
                ],
                complete,
            )
            self.assertEqual(sum(r["budget_front"] for r in rows), n)
            for x in unions:
                if x["size"] == 1:
                    self.assertAlmostEqual(x["support"], x["fixed_support"])
                if x["support"] == 1:
                    self.assertFalse(x["budget_front"])
