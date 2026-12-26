"""Exploratory option representation audit of matched neutral panels (RQ6)."""

import csv
import json
import random
from collections import defaultdict
from functools import lru_cache
from math import comb
from statistics import mean

from .fidelity import FILE, MODELS, NAMES, OUT, PUBLIC, original
from .holdout import partitions

N = 15
CUTS = (70, 80, 90)


@lru_cache(None)
def human_joint(h, n):
    """Joint unique-hit and omission probabilities under subset sampling."""
    hit = both = reverse = 0
    winner = h.index(max(h))
    for subset, w in partitions(h, n):
        if subset[winner] == max(subset) and subset.count(max(subset)) == 1:
            hit += w
            if any(a and not b for a, b in zip(h, subset)):
                both += w
        if (
            2 * max(h) > sum(h)
            and 2 * max(subset) > n
            and subset.index(max(subset)) != winner
        ):
            reverse += w
    return tuple(v / comb(sum(h), n) for v in (hit, both, reverse))


def audit(h, c):
    """Option-level changes and matched, finite-population expectations."""
    total, n = sum(h), sum(c)
    if len(h) != len(c) or not 0 < n <= total or min(h + c) < 0:
        raise ValueError("Incompatible counts")
    options = []
    consensus = {f"human_fc{k}": 0.0 for k in CUTS}
    for i, (a, b) in enumerate(zip(h, c, strict=True), 1):
        p, s = a / total, b / n
        # The marginal count in a random human subset is hypergeometric.
        probs = [
            comb(a, j) * comb(total - a, n - j) / comb(total, n) for j in range(n + 1)
        ]
        for k in CUTS:
            if 2 * max(h) <= total:
                consensus[f"human_fc{k}"] += sum(
                    x for j, x in enumerate(probs) if 100 * j >= k * n
                )
        options.append(
            {
                "option": i,
                "human": a,
                "synthetic": b,
                "share": p,
                "change": s - p,
                "missing": p * (b == 0),
                "absent_prob": probs[0],
                "lower": int(0 < a < max(h)),
            }
        )
    supported = [x for x in options if x["human"]]
    lower = [x for x in options if x["lower"]]
    row = dict(
        missing=sum(x["missing"] for x in options),
        human_missing=sum(x["share"] * x["absent_prob"] for x in options),
        coverage=mean(x["synthetic"] > 0 for x in supported),
        human_coverage=mean(1 - x["absent_prob"] for x in supported),
        recall=mean(x["synthetic"] > 0 for x in lower) if lower else None,
        human_recall=mean(1 - x["absent_prob"] for x in lower) if lower else None,
        amplification=max(x["change"] for x in options),
        suppression=-min(x["change"] for x in options),
        reversal=int(
            2 * max(h) > total and 2 * max(c) > n and h.index(max(h)) != c.index(max(c))
        ),
        eligible=int(2 * max(h) <= total),
        mode_hit=int(c.count(max(c)) == 1 and h.index(max(h)) == c.index(max(c))),
        **consensus,
    )
    for k in CUTS:
        row[f"fc{k}"] = int(row["eligible"] and 100 * max(c) >= k * n)
    row["gap"] = row["missing"] - row["human_missing"]
    row["human_hit"], row["human_both"], row["human_reversal"] = human_joint(
        tuple(h), n
    )
    return row, options


def panels(local_start=2000):
    """Choose either non-overlapping local half. Public seeds are unchanged."""
    if local_start not in (2000, 2015):
        raise ValueError("Unknown local seed block")
    groups = defaultdict(list)
    for path, role, start in [(FILE, "neutral", local_start), (OUT, "public", 4000)]:
        for line in path.read_text().splitlines():
            r = json.loads(line)
            if r["role"] == role and start <= r["seed"] < start + N:
                groups[r["q"], r["model"]].append(r)
    public = {
        q: x["counts"] for q, x in json.loads(PUBLIC.read_text())["items"].items()
    }
    for source, data, start in [
        ("Local", original(), local_start),
        ("Public", public, 4000),
    ]:
        for q, h in data.items():
            for m, name in zip(MODELS, NAMES, strict=True):
                draws = groups[q, m]
                if sorted(x["seed"] for x in draws) != list(range(start, start + N)):
                    raise ValueError((q, m))
                c = [sum(r["choice"] == j + 1 for r in draws) for j in range(len(h))]
                if sum(c) != N:
                    raise ValueError("Invalid selection")
                yield {"source": source, "item": q, "model": name}, h, c


def summarise(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["item"]].append(row["gap"])
    gaps = [mean(g) for g in grouped.values()]
    rng = random.Random(1743)
    draws = sorted(
        sum(rng.choices(gaps, k=len(gaps))) / len(gaps) for _ in range(10000)
    )
    out = {
        k: mean(r[k] for r in rows)
        for k in (
            "missing",
            "human_missing",
            "gap",
            "coverage",
            "human_coverage",
            "recall",
            "human_recall",
            "amplification",
            "suppression",
        )
    }
    out.update(
        n=len(rows),
        lo=draws[249],
        hi=draws[9749],
        hits=sum(r["mode_hit"] for r in rows),
        hit_omissions=sum(r["mode_hit"] and r["missing"] > 0 for r in rows),
    )
    for k in ["eligible", "reversal"] + [
        p + str(t) for t in CUTS for p in ["fc", "human_fc"]
    ]:
        out[k] = sum(r[k] for r in rows)
    out["human_conditional"] = sum(r["human_both"] for r in rows) / sum(
        r["human_hit"] for r in rows
    )
    out["human_reversals"] = sum(r["human_reversal"] for r in rows)
    loo = [(sum(gaps) - x) / (len(gaps) - 1) for x in gaps]
    out.update(loo_min=min(loo), loo_max=max(loo))
    return out


def plot(summary):
    lines = [r"\begin{tikzpicture}[x=.9cm,y=.58cm,font=\scriptsize]"]
    for i in range(9):
        lines.append(
            rf"\draw[black!15] ({i},0.5)--({i},6.5); \node at ({i},0) {{{i}}};"
        )
    for y, m in enumerate(reversed(["All", *NAMES]), 1):
        lines.append(rf"\node[anchor=east] at (-.18,{y}) {{{m}}};")
        for r in summary:
            if r["model"] != m:
                continue
            x = 100 * r["missing"]
            if r["source"] == "Local":
                lines.append(
                    rf"\fill[blue!70!black] ({x:.4f},{y + 0.13}) circle (2pt);"
                )
            else:
                lines.append(
                    rf"\fill[orange!80!black] ({x:.4f},{y - 0.13}) ++(-2pt,-2pt) rectangle ++(4pt,4pt);"
                )
    lines.extend(
        [r"\node at (4,-.75) {Mean omitted share (\%)};", r"\end{tikzpicture}"]
    )
    (FILE.parent.parent / "paper" / "representation_plot.tex").write_text(
        "\n".join(lines) + "\n"
    )


def main():
    cells, options, summary = [], [], []
    for key, h, c in panels():
        row, details = audit(h, c)
        cells.append({**key, **row})
        options.extend({**key, **x} for x in details)
    for source in ["Local", "Public"]:
        for model in ["All", *NAMES]:
            rows = [
                r
                for r in cells
                if r["source"] == source and model in ("All", r["model"])
            ]
            summary.append(dict(source=source, model=model, **summarise(rows)))
    plot(summary)
    for name, records in [("cells", cells), ("options", options), ("summary", summary)]:
        with (FILE.parent / f"representation_{name}.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)


if __name__ == "__main__":
    main()
