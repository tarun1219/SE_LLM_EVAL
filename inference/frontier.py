"""All model subsets, pooled screening and exact equal-budget controls."""

import csv
from itertools import combinations
from math import comb, prod
from statistics import mean

from .representation import FILE, NAMES, panels
from .screening import screen


def fixed(counts, total=15):
    """Marginal retention probabilities, averaging all balanced allocations."""
    k = len(counts)
    n, r = divmod(total, k)
    extra = list(combinations(range(k), r))

    def miss(c, i, m):
        return comb(sum(c) - c[i], m) / comb(sum(c), m)

    return [
        1
        - mean(
            prod(miss(c, i, n + (j in e)) for j, c in enumerate(counts)) for e in extra
        )
        for i in range(len(counts[0]))
    ]


def controls(h, counts):
    d = len(h)
    inc = fixed(counts)
    return {
        "fixed_options": sum(inc),
        "fixed_support": sum(x * y for x, y in zip(h, inc, strict=True)) / sum(h),
        "uniform15": 1 - (1 - 1 / d) ** 15,
        "uniform": 1 - (1 - 1 / d) ** (15 * len(counts)),
        "empirical": sum(x * (1 - (1 - x / sum(h)) ** (15 * len(counts))) for x in h)
        / sum(h),
    }


def dominates(a, b, budget=False):
    gaps = [b["options"] - a["options"], a["support"] - b["support"]]
    if budget:
        gaps.append(b["draws"] - a["draws"])
    return min(gaps) >= -1e-12 and max(gaps) > 1e-12


def evaluate(source, start):
    data = {}
    for k, h, c in panels(start):
        if k["source"] == source:
            data.setdefault(k["item"], (h, {}))[1][k["model"]] = c
    rows = []
    for size in range(1, 6):
        for group in combinations(NAMES, size):
            values = []
            for h, models in data.values():
                counts = [models[m] for m in group]
                pooled = [sum(x) for x in zip(*counts, strict=True)]
                a = controls(h, counts)
                for rule in ("1", "2", "Observed", "All"):
                    x = screen(h, pooled, rule, set())
                    values.append(
                        dict(
                            rule=rule,
                            options=x["options"],
                            support=1 - x["lost"],
                            winner=x["winner"],
                            other=x["other"],
                            random_same_size=x["fraction"],
                            large=int(x["lost"] >= 0.2),
                            **a,
                        )
                    )
            for rule in ("1", "2", "Observed", "All"):
                if rule == "All" and rows and any(x["rule"] == "All" for x in rows):
                    continue
                part = [x for x in values if x["rule"] == rule]
                row = {
                    "source": source,
                    "start": start,
                    "rule": rule,
                    "models": " + ".join(group),
                    "size": size,
                    "draws": size * 15,
                }
                row.update(
                    {
                        key: mean(x[key] for x in part)
                        for key in part[0]
                        if key != "rule"
                    }
                )
                row["worst"] = 1 - min(x["support"] for x in part)
                if rule != "Observed":
                    for key in a:
                        row[key] = None
                if rule == "All":
                    row.update(models="None", size=0, draws=0)
                rows.append(row)
    for row in rows:
        row["front"] = int(not any(dominates(x, row) for x in rows))
        row["budget_front"] = int(not any(dominates(x, row, True) for x in rows))
    return rows


def plot(rows):
    lines = [r"\begin{tikzpicture}[x=1.35cm,y=3.6cm,font=\scriptsize]"]
    for shift, label in [(0, "Local"), (4.6, "Public")]:
        points = [x for x in rows if x["source"] == label and x["start"] != 2015]
        lines.append(rf"\begin{{scope}}[shift={{({shift},0)}}]")
        lines.append(rf"\node at (2.5,1.10) {{\textbf{{{label}}}}};")
        for x in range(1, 5):
            lines.append(rf"\node at ({x},0.12) {{{x}}};")
        for y in (20, 40, 60, 80, 100):
            lines.append(
                rf"\draw[black!15] (1,{y / 100}) -- (4,{y / 100}); \node[left] at (1,{y / 100}) {{{y}}};"
            )
        for front in (0, 1):
            coords = sorted(
                {(r["options"], r["support"]) for r in points if r["front"] == front}
            )
            if front:
                lines.append(
                    r"\draw[teal!80!black,thick] "
                    + " -- ".join(f"({x},{y})" for x, y in coords)
                    + ";"
                )
            for x, y in coords:
                style = "teal!80!black" if front else "black!35"
                lines.append(
                    rf"\fill[{style}] ({x},{y}) circle ({1.7 if front else 1.05}pt);"
                )
        lines.append(r"\end{scope}")
    lines.extend(
        [
            r"\node at (4.8,-.02) {Mean number of options retained};",
            r"\end{tikzpicture}",
        ]
    )
    (FILE.parent.parent / "paper" / "frontier_plot.tex").write_text(
        "\n".join(lines) + "\n"
    )


def main():
    out = []
    summary = []
    for source, start in [("Local", 2000), ("Public", 2000), ("Local", 2015)]:
        rows = evaluate(source, start)
        for row in rows:
            if source == "Public":
                row["start"] = 4000
        out.extend(rows)
        for n in range(1, 6):
            group = [r for r in rows if r["size"] == n and r["rule"] == "Observed"]
            summary.append(
                dict(
                    source=source,
                    start=group[0]["start"],
                    size=n,
                    sets=len(group),
                    complete=sum(x["worst"] == 0 for x in group),
                    **{
                        key: mean(x[key] for x in group)
                        for key in [
                            "options",
                            "support",
                            "fixed_options",
                            "fixed_support",
                            "uniform15",
                            "uniform",
                            "empirical",
                        ]
                    },
                )
            )
    plot(out)
    for name, records in [("frontier", out), ("subsets", summary)]:
        with (FILE.parent / f"{name}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
            w.writeheader()
            w.writerows(records)


if __name__ == "__main__":
    main()
