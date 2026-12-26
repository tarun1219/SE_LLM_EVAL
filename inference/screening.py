"""Retrospective screening and conditional loss, using fixed recorded draws."""

import csv
from functools import lru_cache
from statistics import mean, median

from .holdout import partitions
from .representation import FILE, NAMES, panels

CUTS = (5, 10, 15, 20)


def losses(h, c):
    k = sum(x for x, y in zip(h, c, strict=True) if not y)
    return [k / sum(h), *(int(100 * k >= t * sum(h)) for t in CUTS)]


def hit(h, c):
    return c.count(max(c)) == 1 and c.index(max(c)) == h.index(max(h))


@lru_cache(None)
def reference(h, n):
    totals = [0] * len(h)
    denominator = 0
    tails = [0] * len(CUTS)
    for c, w in partitions(h, n):
        if hit(h, c):
            denominator += w
            for i, x in enumerate(c):
                if not x:
                    totals[i] += w
            for i, x in enumerate(losses(h, c)[1:]):
                tails[i] += x * w
    return [
        sum(x * y for x, y in zip(h, totals, strict=True)) / (sum(h) * denominator),
        *(x / denominator for x in tails),
    ]


def screen(h, c, policy, union):
    """Rank policies keep every boundary tie, including zero-count ties."""
    if policy == "All":
        keep = set(range(len(h)))
    elif policy == "Union":
        keep = union
    else:
        minimum = (
            1 if policy == "Observed" else sorted(c, reverse=True)[int(policy) - 1]
        )
        keep = {i for i, x in enumerate(c) if x >= minimum}
    mode = h.index(max(h))
    return {
        "options": len(keep),
        "fraction": len(keep) / len(h),
        "lost": sum(x for i, x in enumerate(h) if i not in keep) / sum(h),
        "winner": int(mode in keep),
        "other": sum(i != mode for i in keep) / (len(h) - 1),
    }


def summary(rows):
    out = {"hits": len(rows)}
    for i, key in enumerate(["mean", *map(str, CUTS)]):
        for j, who in enumerate(["model", "human"]):
            out[who + key] = mean(r[j][i] for r in rows) if rows else None
        out["gap" + key] = out["model" + key] - out["human" + key] if rows else None
    masses = [r[0][0] for r in rows]
    out.update(
        median=median(masses) if rows else None, maximum=max(masses, default=None)
    )
    return out


def main():
    severity = []
    policies = []
    cells = []
    for source, start in [("Local", 2000), ("Public", 4000), ("Local B", 2015)]:
        data = [
            (k, h, c)
            for k, h, c in panels(2015 if start == 2015 else 2000)
            if k["source"] == source.split()[0]
        ]
        qs = list(dict.fromkeys(k["item"] for k, h, c in data))
        for kind, values in [("none", [""]), ("model", NAMES), ("item", qs)]:
            for value in values:
                rows = [
                    (losses(h, c), reference(tuple(h), sum(c)))
                    for k, h, c in data
                    if k.get(kind) != value and hit(h, c)
                ]
                severity.append(
                    dict(source=source, drop=kind, value=value, **summary(rows))
                )
        for policy in ["1", "2", "Observed", "Union", "All"]:
            results = []
            for q in qs:
                group = [(k, h, c) for k, h, c in data if k["item"] == q]
                union = {i for _, _, c in group for i, x in enumerate(c) if x}
                for k, h, c in group:
                    row = screen(h, c, policy, union)
                    results.append(row)
                    cells.append(
                        dict(
                            source=source,
                            item=q,
                            model=k["model"],
                            policy=policy,
                            **row,
                        )
                    )
            policies.append(
                dict(
                    source=source,
                    policy=policy,
                    **{key: mean(x[key] for x in results) for key in results[0]},
                    worst=max(x["lost"] for x in results),
                )
            )
    for name, rows in [
        ("severity", severity),
        ("policies", policies),
        ("policy_cells", cells),
    ]:
        with (FILE.parent / f"{name}.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
