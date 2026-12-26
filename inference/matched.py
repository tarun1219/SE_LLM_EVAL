"""RQ6 weighting, sampling and model dependence. Read only the archived draws."""

import csv
import random
from collections import defaultdict
from functools import lru_cache
from math import comb, fsum
from statistics import mean, median

from .fidelity import FILE, NAMES, score
from .holdout import partitions
from .representation import N, audit, panels

# Post-hoc coding by what an answer asserts, not by which model matched.
TYPES = {
    "Attitude": (1, 3, 4, "AIAcc", "AIComplex", "AIThreat"),
    "Scenario": (9, 10, 11, 12),
    "Behaviour": (
        5,
        7,
        "BuildvsBuy",
        "SOVisitFreq",
        "AISelect",
        "TimeSearching",
        "TimeAnswering",
    ),
    "Status": ("RemoteWork", "SOAccount"),
    "Organisation": ("PurchaseInfluence", "ProfessionalCloud"),
}
B = 10000


CUTS = (10, 20, 30)


@lru_cache(None)
def loss_reference(h, n):
    """Exact upper tails of total omitted mass, allowing joint omissions."""
    total = sum(h)
    weights = {t: 0 for t in CUTS}
    for subset, w in partitions(h, n):
        lost = sum(x for x, y in zip(h, subset, strict=True) if not y)
        for t in CUTS:
            if 100 * lost >= t * total:
                weights[t] += w
    return {f"human_{t}": w / comb(total, n) for t, w in weights.items()}


def study(source, start):
    if (source, start) not in (("Local", 2000), ("Local", 2015), ("Public", 4000)):
        raise ValueError("Unknown instrument and seed block")
    data = []
    for key, h, c in panels(start if source == "Local" else 2000):
        if key["source"] != source:
            continue
        (category,) = [name for name, qs in TYPES.items() if key["item"] in qs]
        measures = score(h, c)
        row, _ = audit(h, c)
        # A comparator with replacement avoids the finite population correction.
        empirical = fsum(x / sum(h) * (1 - x / sum(h)) ** N for x in h)
        lost = sum(x for x, y in zip(h, c, strict=True) if not y)
        row.update(loss_reference(tuple(h), N))
        row.update({f"model_{t}": int(100 * lost >= t * sum(h)) for t in CUTS})
        data.append(
            {
                **key,
                "kind": category,
                **row,
                "iid": empirical,
                "top1": measures["top1"],
                "tv": measures["TV"],
                "chance": measures["chance1"],
            }
        )
    return data


def blocks(rows):
    """One record per question. Each synthetic hit gets its item's conditional control."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["item"]].append(r)
    output = []
    for q, rs in groups.items():
        r = rs[0]
        hits = sum(a["mode_hit"] for a in rs)
        omissions = sum(a["mode_hit"] and a["missing"] > 0 for a in rs)
        baseline = r["human_both"] / r["human_hit"]
        output.append(
            {
                "item": q,
                "kind": r["kind"],
                "models": len(rs),
                "hits": hits,
                "omitted_hits": omissions,
                "conditional": baseline,
                "human_hit": r["human_hit"],
                "human_both": r["human_both"],
                "mean_mass": mean(a["missing"] for a in rs),
                "human_mass": r["human_missing"],
                "iid_mass": r["iid"],
                "tv": mean(a["tv"] for a in rs),
                "top1": mean(a["top1"] for a in rs),
                "chance": r["chance"],
            }
        )
    return output


def compare(items):
    """Retain empty denominators as undefined, never as zero omissions."""
    supported = [r for r in items if r["hits"]]
    k = sum(r["hits"] for r in items)
    lost = sum(r["omitted_hits"] for r in items)
    natural = fsum(r["human_both"] for r in items) / fsum(r["human_hit"] for r in items)
    matched = fsum(r["conditional"] * r["hits"] for r in supported) / k if k else None
    cond = lost / k if k else None
    equal = mean(r["omitted_hits"] / r["hits"] for r in supported) if k else None
    eqhuman = mean(r["conditional"] for r in supported) if k else None
    return {
        "items": len(items),
        "eligible_items": len(supported),
        "hits": k,
        "omitted_hits": lost,
        "synthetic": cond,
        "natural": natural,
        "matched": matched,
        "matched_gap": cond - matched if k else None,
        "equal_synthetic": equal,
        "equal_human": eqhuman,
        "equal_gap": equal - eqhuman if k else None,
    }


def intervals(items, repeats=B):
    """Resample whole questions. Use nearest ranks for the 2.5% and 97.5% endpoints."""
    rng = random.Random(2817)
    rates = [
        (x["hits"], x["omitted_hits"] - x["hits"] * x["conditional"]) for x in items
    ]
    values = {"matched": [], "equal": []}
    for _ in range(repeats):
        selected = rng.choices(rates, k=len(rates))
        denom = sum(x for x, _ in selected)
        if denom:
            values["matched"].append(fsum(y for x, y in selected) / denom)
            values["equal"].append(
                fsum(y / x for x, y in selected if x) / sum(x > 0 for x, y in selected)
            )
    n = len(values["matched"])
    out = {"draws": repeats, "no_hits": repeats - n}
    for name, vals in values.items():
        vals.sort()
        out[name + "_low"] = vals[(n - 1) // 40] if n else None
        out[name + "_high"] = vals[(39 * n - 1) // 40] if n else None
    return out


def report(rows, uncertainty=False):
    items = blocks(rows)
    masses = [x["missing"] for x in rows]
    out = dict(
        n=len(rows), **compare(items), median_mass=median(masses), max_mass=max(masses)
    )
    for k in ("mean_mass", "human_mass", "iid_mass", "tv", "top1", "chance"):
        out[k] = mean(x[k] for x in items)
    for t in CUTS:
        for kind in ("model", "human"):
            column = f"{kind}_{t}"
            out[column] = mean(r[column] for r in rows)
    if uncertainty:
        out.update(intervals(items))
        # Unconditional severity is estimable on every item, including zero-hit ones.
        for t in CUTS:
            excess = [
                mean(
                    r[f"model_{t}"] - r[f"human_{t}"]
                    for r in rows
                    if r["item"] == x["item"]
                )
                for x in items
            ]
            rng = random.Random(2817)
            dist = sorted(
                fsum(rng.choices(excess, k=len(excess))) / len(excess) for _ in range(B)
            )
            out[f"excess{t}_low"] = dist[249]
            out[f"excess{t}_high"] = dist[9749]
    return out


def write(name, rows):
    with (FILE.parent / f"matched_{name}.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def tables(summary, models, constructs):
    """Typeset point estimates from unrounded summaries. Gaps are in points."""

    def fmt(value):
        return f"{100 * value:.2f}"

    def span(low, high):
        return f"$[{fmt(low)}, {fmt(high)}]$"

    def table(name, rows):
        path = FILE.parent.parent / "paper" / f"matched_{name}.tex"
        path.write_text(
            "".join(" & ".join(map(str, row)) + r" \\" + "\n" for row in rows)
        )

    weighted, tails, influence, types = [], [], [], []
    for r in summary:
        label = r["source"] if r["start"] != 2015 else "Local B"
        for scheme, m, h, key in [
            ("Per hit", "synthetic", "matched", "matched"),
            ("Per item", "equal_synthetic", "equal_human", "equal"),
        ]:
            weighted.append(
                [
                    label,
                    scheme,
                    fmt(r[m]),
                    fmt(r[h]),
                    fmt(r[key + "_gap"]),
                    span(r[key + "_low"], r[key + "_high"]),
                ]
            )
        if r["start"] == 2015:
            continue
        for t in CUTS:
            m, h = r[f"model_{t}"], r[f"human_{t}"]
            tails.append(
                [
                    label,
                    t,
                    fmt(m),
                    fmt(h),
                    fmt(m - h),
                    span(r[f"excess{t}_low"], r[f"excess{t}_high"]),
                ]
            )
    for name in NAMES:
        row = [name]
        for instrument in ["Local", "Public"]:
            pair = {
                r["action"]: r
                for r in models
                if r["source"] == instrument
                and r["start"] != 2015
                and r["model"] == name
            }
            one, other = pair["only"], pair["drop"]
            row.extend(
                [
                    str(one["omitted_hits"]) + "/" + str(one["hits"])
                    if one["hits"]
                    else "--",
                    fmt(one["max_mass"]),
                    fmt(other["mean_mass"]),
                    fmt(other["matched_gap"]),
                ]
            )
        influence.append(row)
    for r in constructs:
        if r["start"] == 2015 or r["type"] in ("Attitude or scenario", "Other"):
            continue
        types.append(
            [
                r["source"],
                r["type"],
                r["items"],
                r["hits"],
                fmt(r["top1"]),
                fmt(r["chance"]),
                fmt(r["mean_mass"]),
                fmt(r["human_mass"]),
            ]
        )
    for name, lines in [
        ("weighting", weighted),
        ("tail", tails),
        ("influence", influence),
        ("types", types),
    ]:
        table(name, lines)


def main():
    summary, models, constructs, questions, deleted = [], [], [], [], []
    for source, start in [("Local", 2000), ("Public", 4000), ("Local", 2015)]:
        rows = study(source, start)
        prefix = {"source": source, "start": start}
        summary.append({**prefix, **report(rows, True)})
        for block in blocks(rows):
            questions.append({**prefix, **block})
            keep = [r for r in rows if r["item"] != block["item"]]
            deleted.append({**prefix, "drop": block["item"], **report(keep)})
        for model in NAMES:
            for action in ["only", "drop"]:
                subset = [
                    r for r in rows if (r["model"] == model) == (action == "only")
                ]
                models.append(
                    {**prefix, "action": action, "model": model, **report(subset, True)}
                )
        for label in [*TYPES, "Attitude or scenario", "Other"]:
            subset = [
                r
                for r in rows
                if r["kind"] == label
                or (
                    label in ("Attitude or scenario", "Other")
                    and (r["kind"] in ("Attitude", "Scenario"))
                    == (label == "Attitude or scenario")
                )
            ]
            if subset:
                constructs.append({**prefix, "type": label, **report(subset)})
    tables(summary, models, constructs)
    for name, records in [
        ("summary", summary),
        ("models", models),
        ("constructs", constructs),
        ("items", questions),
        ("deletions", deleted),
    ]:
        write(name, records)


if __name__ == "__main__":
    main()
