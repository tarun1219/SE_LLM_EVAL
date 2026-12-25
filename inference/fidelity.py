"""RQ5, within-seed rotation tests and external replication."""

import json
import math
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean

from .benchmarks import (
    FILE,
    ITEMS,
    MODELS,
    NAMES,
    ROLES,
    expected,
    load_human,
    save,
    validate,
    write_table,
)
from .followup import EXTRA, OUT, PUBLIC, schedule
from .holdout import partitions
from .reanalyse import QUESTIONNAIRE


def score(h, c):
    """Top-k inclusion credit averaged over random tie breaking, tau-b and TV."""
    if len(h) != len(c) or h.count(max(h)) != 1 or not sum(c):
        raise ValueError(
            "Requires same support, unique human mode and nonempty model counts"
        )
    winner = h.index(max(h))
    ahead = sum(x > c[winner] for x in c)
    tied = c.count(c[winner])

    def credit(k):
        return min(1, max(0, (k - ahead) / tied))

    def sign(x):
        return int(x > 0) - int(x < 0)

    pairs = [
        (sign(h[i] - h[j]), sign(c[i] - c[j]))
        for i, j in combinations(range(len(h)), 2)
    ]
    scale = math.sqrt(sum(abs(x) for x, _ in pairs) * sum(abs(y) for _, y in pairs))
    majority = 2 * max(h) > sum(h)
    other = max(x for i, x in enumerate(c) if i != winner)
    return {
        "result": "miss" if ahead else ("tie" if tied > 1 else "hit"),
        "top1": credit(1),
        "top2": credit(2),
        "chance1": 1 / len(h),
        "chance2": 2 / len(h),
        "tau": sum(x * y for x, y in pairs) / scale if scale else None,
        "human_majority": int(majority),
        "reversal": int(majority and 2 * other > sum(c)),
        "TV": sum(abs(a / sum(h) - b / sum(c)) for a, b in zip(h, c)) / 2,
    }


def decision(h, rows):
    d = len(h)
    c = [sum(row["choice"] == i + 1 for row in rows) for i in range(d)]
    pos = Counter(int(r["raw"]) for r in rows)
    # Cross every observed position with every order, breaking their pairing.
    crossed = Counter()
    for r in rows:
        for p, n in pos.items():
            crossed[r["order"][p - 1]] += n
    position_only = [crossed[i + 1] for i in range(d)]
    assert sum(position_only) == len(rows) ** 2
    p = [a / sum(h) for a in h]
    return dict(
        n=len(rows),
        human_n=sum(h),
        human=" ".join(map(str, h)),
        counts=" ".join(map(str, c)),
        **score(h, c),
        position_TV=score(h, position_only)["TV"],
        uniform_TV=expected(p, [1 / d] * d, len(rows))[1],
        capped=sum(r["stop"] == "length" for r in rows),
    )


def summarize(rows):
    tau = [r["tau"] for r in rows if r["tau"] is not None]
    return dict(
        cells=len(rows),
        hits=sum(r["result"] == "hit" for r in rows),
        ties=sum(r["result"] == "tie" for r in rows),
        misses=sum(r["result"] == "miss" for r in rows),
        tau=mean(tau) if tau else None,
        tau_n=len(tau),
        majority_n=sum(r["human_majority"] for r in rows),
        reversals=sum(r["reversal"] for r in rows),
        **{
            k: mean(r[k] for r in rows)
            for k in [
                "top1",
                "top2",
                "chance1",
                "chance2",
                "TV",
                "position_TV",
                "uniform_TV",
            ]
        },
        capped=sum(r["capped"] for r in rows),
    )


def original():
    h = load_human()
    return {
        q: [h[q][(i + 1,)] for i in range(len(QUESTIONNAIRE[q - 1]["answers"]))]
        for q in ITEMS
    }


def check_followup(rows, old):
    hashes = {r["model"]: r["digest"] for r in old}
    keys = {(m, q, r, s): o for m in MODELS for q, r, o, s in schedule(m)}
    for r in rows:
        m = r["model"]
        order = keys.pop((m, r["q"], r["role"], r["seed"]), None)
        if (
            not order
            or order != r["order"]
            or hashes[m] != r["digest"]
            or r["version"] != "0.24.0"
        ):
            raise ValueError("Unscheduled order, duplicate, or changed runtime")
        if (
            r["raw"] not in map(str, range(1, len(order) + 1))
            or order[int(r["raw"]) - 1] != r["choice"]
            or r["stop"] not in ("stop", "length")
        ):
            raise ValueError("Inspect termination and raw code")
    if keys:
        raise ValueError("Missing responses")


def modal_stability(h, n):
    """Exact chance a human subset recovers the observed full-sample mode."""
    winner = h.index(max(h))
    mass = 0
    credit = 0.0
    for sample, weight in partitions(h, n):
        mass += weight
        if sample[winner] == max(sample):
            credit += weight / sample.count(max(sample))
    if mass != math.comb(sum(h), n):
        raise ValueError("incomplete sample mass")
    return credit / mass


def main():
    old = list(map(json.loads, FILE.read_text().splitlines()))
    validate(old, MODELS)
    additional = list(map(json.loads, OUT.read_text().splitlines()))
    check_followup(additional, old)
    groups = defaultdict(list)
    for r in old + additional:
        groups[r["model"], r["role"], r["q"]].append(r)
    sources = {
        "local": original(),
        "external": {
            k: a["counts"] for k, a in json.loads(PUBLIC.read_text())["items"].items()
        },
    }
    stability = [
        {"source": source, "q": q, "n": n, "top1": modal_stability(h, n)}
        for source, items in sources.items()
        for q, h in items.items()
        for n in ([15, 30] if source == "local" else [15])
    ]
    save("human_modes.csv", stability)
    details = []
    summaries = []
    rotations = []
    wording = []
    for m, name in zip(MODELS, NAMES, strict=True):
        for source, items in sources.items():
            rows = []
            for role in ROLES if source == "local" else ["public"]:
                for q, h in items.items():
                    rows.append(
                        dict(
                            source=source,
                            model=name,
                            role=role,
                            q=q,
                            **decision(h, groups[m, role, q]),
                        )
                    )
            details.extend(rows)
            summaries.append(dict(source=source, model=name, **summarize(rows)))
        for q, h in sources["local"].items():
            base = {r["seed"]: r for r in groups[m, "neutral", q]}
            shifted = groups[m, "shift", q]
            for b in shifted:
                a = base[b["seed"]]
                if a["order"][1:] + a["order"][:1] != b["order"]:
                    raise ValueError("Not a rotation")
                result = (
                    "same position"
                    if a["raw"] == b["raw"]
                    else ("same answer" if a["choice"] == b["choice"] else "neither")
                )
                others = [
                    row
                    for row in shifted
                    if row["order"] == b["order"] and row["seed"] != b["seed"]
                ]
                rotations.append(
                    {
                        "model": name,
                        "q": q,
                        "seed": b["seed"],
                        "outcome": result,
                        "other_seed_position": mean(
                            a["raw"] == row["raw"] for row in others
                        ),
                        "other_seed_answer": mean(
                            a["choice"] == row["choice"] for row in others
                        ),
                    }
                )
            if m in MODELS[2:]:
                for role in [*ROLES, *EXTRA]:
                    rows = [r for r in groups[m, role, q] if r["seed"] < 2012]
                    assert len(rows) == 12
                    wording.append(
                        dict(model=name, q=q, role=role, **decision(h, rows))
                    )
    for source in sources:
        summaries.append(
            dict(
                source=source,
                model="Pooled",
                **summarize([r for r in details if r["source"] == source]),
            )
        )
    matched = []
    for m, name in zip(MODELS, NAMES, strict=True):
        # First 15 neutral draws, preserving the original permutation schedule.
        rows = [
            decision(h, [r for r in groups[m, "neutral", q] if r["seed"] < 2015])
            for q, h in sources["local"].items()
        ]
        matched.append(dict(model=name, **summarize(rows)))
    save("neutral15.csv", matched)
    save("decision_items.csv", details)
    save("decision_summary.csv", summaries)
    save("paired_rotation.csv", rotations)
    save("wording_items.csv", wording)

    def rows_for(name):
        return [r for r in summaries if r["model"] == name]

    table = []
    for name in [*NAMES, "Pooled"]:
        a, b = rows_for(name)
        rot = Counter(
            r["outcome"] for r in rotations if name == "Pooled" or r["model"] == name
        )
        table.append(
            [
                name,
                a["top1"],
                a["top2"],
                a["tau"],
                rot["same position"] / rot.total(),
                rot["same answer"] / rot.total(),
                b["top1"],
                b["top2"],
                b["tau"],
                b["TV"],
            ]
        )
    write_table("fidelity.tex", table)
    alt = [
        dict(
            model=name,
            **{
                role: mean(
                    r["TV"] for r in wording if r["model"] == name and r["role"] == role
                )
                for role in [*ROLES, *EXTRA]
            },
        )
        for name in NAMES[2:]
    ]
    save("wording_summary.csv", alt)
    write_table("wording.tex", [list(r.values()) for r in alt])
    write_table(
        "public_items.tex",
        [
            [
                q,
                sum(h),
                len(h),
                sum(r["result"] == "hit" for r in details if r["q"] == q),
                mean(r["TV"] for r in details if r["q"] == q),
                mean(r["uniform_TV"] for r in details if r["q"] == q),
            ]
            for q, h in sources["external"].items()
        ],
    )


if __name__ == "__main__":
    main()
