"""Exact marginalisation over all item-level partitions of 46 records into 30 and 16."""

from collections import Counter
from math import comb
from statistics import mean

from .reanalyse import QUESTIONNAIRE, save


def partitions(counts, size):
    """All feasible test histograms, with multiplicity under record sampling."""
    if len(counts) == 1:
        if 0 <= size <= counts[0]:
            yield (size,), comb(counts[0], size)
        return
    for k in range(max(0, size - sum(counts[1:])), min(counts[0], size) + 1):
        for tail, weight in partitions(counts[1:], size - k):
            yield (k,) + tail, comb(counts[0], k) * weight


def evaluate(counts, predictions, n=30):
    """Score fixed predictions and training-only rules on each test histogram."""
    d = len(counts)
    t = sum(counts) - n
    denom = comb(sum(counts), t)
    if t <= 0 or n <= 0:
        raise ValueError("Both training and test sets must be nonempty")
    marginal = [Counter() for _ in counts]
    mass = 0
    mode = empirical = 0.0
    for test, w in partitions(counts, t):
        mass += w
        train = tuple(c - k for c, k in zip(counts, test))
        largest = max(train)
        ties = [k for k, f in zip(test, train) if f == largest]
        mode += w * (1 - mean(ties) / t)
        empirical += w * sum(abs(f / n - k / t) for f, k in zip(train, test)) / 2
        for distribution, k in zip(marginal, test):
            distribution[k] += w
    if mass != denom:
        raise ValueError("Partition weights do not sum to the number of splits")
    scores = {"Training mode": mode / denom, "Training histogram": empirical / denom}
    # Uniform choices are independent of the split. Integrate each binomial
    # option count against the corresponding test count distribution.
    scores["Uniform"] = sum(
        w * comb(n, j) * (d - 1) ** (n - j) * abs(j / n - k / t)
        for dist in marginal
        for k, w in dist.items()
        for j in range(n + 1)
    ) / (2 * denom * d**n)
    for name, prediction in predictions.items():
        if len(prediction) != d or sum(prediction) != n:
            raise ValueError("Prediction does not match instrument or sample size")
        scores[name] = sum(
            w * abs(j / n - k / t)
            for dist, j in zip(marginal, prediction)
            for k, w in dist.items()
        ) / (2 * denom)
    return scores


def report(humans, details, orders, items):
    rows = []
    for q in items:
        d = len(QUESTIONNAIRE[q - 1]["answers"])
        counts = [humans[q][(i + 1,)] for i in range(d)]
        predictions = {
            r["model"] + " / " + r["role"]: list(map(int, r["counts"].split()))
            for r in details
            if r["q"] == q
        }
        first = Counter(
            o[0]
            for (item, role, _), o in orders.items()
            if item == q and role == "neutral"
        )
        predictions["First position"] = [first[i + 1] for i in range(d)]
        for method, tv in evaluate(counts, predictions).items():
            rows.append({"q": q, "method": method, "expected_TV": tv})
    save("heldout_items.csv", rows)
    means = [
        {
            "method": method,
            "expected_TV": mean(
                r["expected_TV"] for r in rows if r["method"] == method
            ),
        }
        for method in sorted({r["method"] for r in rows})
    ]
    save("heldout_summary.csv", means)
