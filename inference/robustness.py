"""Question-level sensitivity analysis. Run after inference.fidelity."""

import csv
import json
import random
from collections import defaultdict
from statistics import mean

from .fidelity import (
    FILE,
    MODELS,
    NAMES,
    OUT,
    PUBLIC,
    decision,
    original,
    save,
    write_table,
)

STRATA = {
    "Circumstances": ["RemoteWork", "SOAccount"],
    "Organisation": ["PurchaseInfluence", "ProfessionalCloud"],
    "Behaviour": ["SOVisitFreq", "TimeSearching", "TimeAnswering"],
    "AI perceptions": ["AIAcc", "AIComplex", "AIThreat"],
    "Technology choices": ["BuildvsBuy", "AISelect"],
}
PUBLIC_ITEMS = [q for qs in STRATA.values() for q in qs]
B = 10000


def inputs():
    counts = {
        q: item["counts"] for q, item in json.loads(PUBLIC.read_text())["items"].items()
    }
    if sorted(counts) != sorted(PUBLIC_ITEMS):
        raise ValueError("Public items must form a partition")
    groups = defaultdict(list)
    for path in (FILE, OUT):
        with path.open() as f:
            for r in map(json.loads, f):
                if r["role"] == "public" or (
                    r["role"] == "neutral" and r["seed"] < 2015
                ):
                    groups[r["model"], r["q"]].append(r)
    panels = {}
    for q, h in {**original(), **counts}.items():
        for m, label in zip(MODELS, NAMES, strict=True):
            responses = groups[m, q]
            if len({r["seed"] for r in responses}) != 15 or len(responses) != 15:
                raise ValueError("Incomplete matched cell")
            a = decision(h, responses)
            # This is always-first, even on imperfectly balanced local orders.
            first = decision(
                h, [dict(r, choice=r["order"][0], raw="1") for r in responses]
            )
            panels[q, label] = {
                "top1": a["top1"],
                "chance": a["chance1"],
                "top2": a["top2"],
                "tv": a["TV"],
                "first": first["TV"],
                "uniform": a["uniform_TV"],
                "excess": a["top1"] - a["chance1"],
                "gap": a["TV"] - first["TV"],
            }
    return panels


def aggregate(panels, qs, models=NAMES):
    cells = [panels[q, m] for q in qs for m in models]
    return {k: mean(a[k] for a in cells) for k in cells[0]}


def beats(value):
    return value < -1e-12


def omissions(panels):
    out = []
    for kind, excluded in [
        ("none", {"none": []}),
        ("item", {q: [q] for q in PUBLIC_ITEMS}),
        ("category", STRATA),
    ]:
        for omit, skip in excluded.items():
            keep = [q for q in PUBLIC_ITEMS if q not in skip]
            gaps = {m: aggregate(panels, keep, [m])["gap"] for m in NAMES}
            out.append(
                dict(
                    unit=kind,
                    omitted=omit,
                    n=len(keep),
                    wins=sum(map(beats, gaps.values())),
                    **aggregate(panels, keep),
                    **gaps,
                )
            )
    return out


def draws(n, seed, b=B):
    rng = random.Random(seed)
    return [[rng.randrange(n) for _ in range(n)] for _ in range(b)]


def interval(values, indices):
    samples = sorted(sum(values[i] for i in ix) / len(ix) for ix in indices)
    return (
        mean(values),
        samples[len(samples) // 40 - 1],
        samples[39 * len(samples) // 40 - 1],
    )


def uncertainty(panels):
    out = []
    for name, qs, seed in [
        ("local", list(original()), 956),
        ("public", PUBLIC_ITEMS, 957),
    ]:
        ix = draws(len(qs), seed)
        for model in [*NAMES, "Pooled"]:
            item = [
                aggregate(panels, [q], NAMES if model == "Pooled" else [model])
                for q in qs
            ]
            for metric in ("top1", "top2", "excess", "gap", "tv"):
                point, low, high = interval([a[metric] for a in item], ix)
                out.append(
                    {
                        "instrument": name,
                        "model": model,
                        "metric": metric,
                        "estimate": point,
                        "low": low,
                        "high": high,
                    }
                )
    with (FILE.parent / "paired_rotation.csv").open() as f:
        paired = list(csv.DictReader(f))
    qs = list(original())
    diff = [
        mean(
            int(r["outcome"] == "same position") - int(r["outcome"] == "same answer")
            for r in paired
            if int(r["q"]) == q
        )
        for q in qs
    ]
    point, low, high = interval(diff, draws(len(qs), 956))
    out.append(
        {
            "instrument": "local",
            "model": "Pooled",
            "metric": "rotation_gap",
            "estimate": point,
            "low": low,
            "high": high,
        }
    )
    return out


def main():
    panels = inputs()
    deleted = omissions(panels)
    save("public_omissions.csv", deleted)
    strata = [
        dict(category=k, fields=" ".join(qs), n=len(qs), **aggregate(panels, qs))
        for k, qs in STRATA.items()
    ]
    save("public_categories.csv", strata)
    write_table(
        "strata.tex",
        [
            [a[k] for k in ("category", "n", "top1", "chance", "tv", "first", "gap")]
            for a in strata
        ],
    )
    bounds = uncertainty(panels)
    save("item_uncertainty.csv", bounds)
    rows = []
    for m in NAMES:
        full = deleted[0][m]
        changes = [r[m] for r in deleted if r["unit"] == "item"]
        b = next(
            x
            for x in bounds
            if x["instrument"] == "public" and x["model"] == m and x["metric"] == "gap"
        )
        rows.append(
            [
                m,
                full,
                min(changes),
                max(changes),
                sum(map(beats, changes)),
                b["low"],
                b["high"],
            ]
        )
    write_table("deletion.tex", rows)


if __name__ == "__main__":
    main()
