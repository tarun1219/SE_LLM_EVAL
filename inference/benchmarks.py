"""Reproduce the ESEM single-choice comparison without network or model access."""

import json
import math
import random
from collections import Counter
from statistics import mean

from .holdout import report
from .reanalyse import (
    MULTI,
    QUESTIONNAIRE,
    QUESTIONS,
    ROOT,
    distances,
    entropy,
    load_human,
    matched,
    sampling_tv,
    save,
)
from .replicate import FILE, MODELS, ROLES, plan

ITEMS = sorted(set(QUESTIONS) - MULTI)
N = 30
NAMES = [
    "DeepSeek-Coder 6.7B",
    "Mistral 7B",
    "Llama 3.2 1B",
    "Qwen2.5 0.5B",
    "SmolLM2 360M",
]
PAPER = ROOT / "paper"
SEEDS = list(range(2000, 2000 + N))


def expected(target, probs, n):
    """Expected plugin H and TV to a fixed target for n iid categorical draws."""
    h = tv = 0.0
    for p, r in zip(target, probs, strict=True):
        for k in range(n + 1):
            weight = math.comb(n, k) * r**k * (1 - r) ** (n - k)
            if k:
                h -= weight * k / n * math.log2(k / n)
            tv += weight * abs(p - k / n) / 2
    return h, tv


def baselines(humans):
    rows = []
    for q in ITEMS:
        counts = humans[q]
        d = len(QUESTIONNAIRE[q - 1]["answers"])
        p = [counts[(i,)] / sum(counts.values()) for i in range(1, d + 1)]
        assert abs(sum(p) - 1) < 1e-9
        rules = {
            "Uniform": [1 / d] * d,
            "Mode": [float(i == p.index(max(p))) for i in range(d)],
            "Empirical": p,
        }
        for n in (10, N):
            scores = {label: expected(p, r, n) for label, r in rules.items()}
            scores["Human subset"] = matched(counts, n), sampling_tv(counts, n)
            for rule, (h, tv) in scores.items():
                rows.append({"q": q, "n": n, "rule": rule, "H": h, "TV": tv})
    return rows


def validate(records, models):
    expected_keys = {(m, q, r, s): o for m in models for q, r, o, s in plan()}
    versions = set()
    hashes = {}
    panels = {}
    for row in records:
        m, q, r, s = [row[k] for k in ("model", "q", "role", "seed")]
        order = expected_keys.pop((m, q, r, s), None)
        if order is None or row["order"] != order:
            raise ValueError("Unexpected, duplicate, or unpaired record")
        if hashes.setdefault(m, row["digest"]) != row["digest"]:
            raise ValueError("Changed model digest")
        versions.add(row["version"])
        if row["stop"] not in ("stop", "length"):
            raise ValueError("Unexpected termination")
        raw = row["raw"]
        if (
            raw not in map(str, range(1, len(order) + 1))
            or order[int(raw) - 1] != row["choice"]
        ):
            raise ValueError("Invalid response or mapping; inspect before analysis")
        panels.setdefault((m, r, q), {})[s] = row["choice"]
    if expected_keys or len(versions) != 1:
        raise ValueError("Incomplete design or mixed runtimes")
    return panels


def write_table(name, rows):
    (PAPER / name).write_text(
        "".join(
            " & ".join(f"{x:.3f}" if isinstance(x, float) else str(x) for x in row)
            + r" \\"
            + "\n"
            for row in rows
        )
    )


def fixed_position(humans):
    # Model-free comparison under exactly the same ordering schedule.
    rows = []
    for q in ITEMS:
        c = Counter(
            (order[0],)
            for item, role, order, _ in plan()
            if item == q and role == "neutral"
        )
        rows.append(
            {
                "q": q,
                "n": N,
                "rule": "First position",
                "H": entropy(c),
                "TV": distances(c, humans[q])[0],
            }
        )
    return rows


def main():
    humans = load_human()
    refs = baselines(humans)
    first = fixed_position(humans)
    save("baselines.csv", refs + first)
    base = []
    for rule in ("Uniform", "Mode", "Empirical", "Human subset"):
        base.append(
            [rule]
            + [
                mean(r[k] for r in refs if r["n"] == n and r["rule"] == rule)
                for n in (10, N)
                for k in ("H", "TV")
            ]
        )
    write_table("baselines.tex", base)
    print(base, "First position", mean(a["TV"] for a in first))
    with FILE.open() as f:
        records = list(map(json.loads, f))
    panels = validate(records, MODELS)
    capped = {
        (r["model"], r["role"], r["q"], r["seed"])
        for r in records
        if r["stop"] == "length"
    }
    uniform = {r["q"]: r["TV"] for r in refs if r["rule"] == "Uniform" and r["n"] == N}
    # Draw the same seed subsets for every item, role and model.
    rng = random.Random(729)
    draws = [rng.sample(SEEDS, 10) for _ in range(2000)]
    orders = {(q, r, s): order for q, r, order, s in plan()}
    details = []
    summary = []
    table = []
    for model, label in zip(MODELS, NAMES, strict=True):
        for role in ROLES:
            items = []
            for q in ITEMS:
                c = Counter((x,) for x in panels[model, role, q].values())
                tv, js = distances(c, humans[q])
                pos = Counter(
                    orders[q, role, s].index(answer) + 1
                    for s, answer in panels[model, role, q].items()
                )
                uncapped = Counter(
                    (v,)
                    for s, v in panels[model, role, q].items()
                    if (model, role, q, s) not in capped
                )
                if not uncapped:
                    raise ValueError(
                        "No uncapped answers left for sensitivity analysis"
                    )
                items.append(
                    {
                        "model": label,
                        "role": role,
                        "q": q,
                        "H": entropy(c),
                        "TV": tv,
                        "JS": js,
                        "capped": N - sum(uncapped.values()),
                        "uncapped_TV": distances(uncapped, humans[q])[0],
                        "uniform_TV": uniform[q],
                        "position_share": max(pos.values()) / N,
                        "choice_share": max(c.values()) / N,
                        "positions": " ".join(
                            str(pos[i + 1])
                            for i in range(len(QUESTIONNAIRE[q - 1]["answers"]))
                        ),
                        "counts": " ".join(
                            str(c[(i + 1,)])
                            for i in range(len(QUESTIONNAIRE[q - 1]["answers"]))
                        ),
                    }
                )
            details.extend(items)
            avg = {
                k: mean(a[k] for a in items)
                for k in ("H", "TV", "JS", "position_share", "choice_share")
            }
            if role == "neutral":
                neutral = items
            delta = [a["TV"] - b["TV"] for a, b in zip(items, neutral)]
            leave = [(sum(delta) - x) / (len(delta) - 1) for x in delta]
            # Seed subset distances, with the target distribution held fixed.
            tot = [0.0] * len(draws)
            for q in ITEMS:
                answers = panels[model, role, q]
                p = {
                    key[0]: v / sum(humans[q].values()) for key, v in humans[q].items()
                }
                for j, seeds in enumerate(draws):
                    c = Counter(answers[s] for s in seeds)
                    tot[j] += max(
                        0, 1 - sum(min(n / 10, p.get(i, 0)) for i, n in c.items())
                    ) / len(ITEMS)
            tot.sort()
            summary.append(
                dict(
                    model=label,
                    role=role,
                    **avg,
                    capped=sum(a["capped"] for a in items),
                    uncapped_TV=mean(a["uncapped_TV"] for a in items),
                    below_uniform=sum(a["TV"] < a["uniform_TV"] for a in items),
                    delta=mean(delta),
                    loo_min=min(leave),
                    loo_max=max(leave),
                    TV10=mean(tot),
                    low10=tot[49],
                    high10=tot[1949],
                )
            )
            table.append(
                [
                    label,
                    role,
                    avg["H"],
                    avg["TV"],
                    avg["JS"],
                    mean(delta),
                    f"{mean(tot):.3f} [{tot[49]:.3f}, {tot[1949]:.3f}]",
                ]
            )
    save("replication_items.csv", details)
    save("replication_summary.csv", summary)
    write_table("replication.tex", table)
    contrast_plot(summary)
    report(humans, details, orders, ITEMS)


def contrast_plot(summary):
    lines = [r"\begin{tikzpicture}[x=1cm,y=.62cm,font=\small]"]
    lo = min(-0.02, min(row["loo_min"] for row in summary))
    hi = max(0.02, max(row["loo_max"] for row in summary))
    bound = math.ceil(100 * max(abs(lo), hi) / 2) * 0.02
    for step in range(-2, 3):
        x = step * 2
        lines.append(
            rf"\draw[black!20] ({x},.35) -- ({x},10.6); \node at ({x},-.15) {{{step * bound / 2:.2f}}};"
        )
    lines.append(r"\draw[black!65] (0,.35) -- (0,10.6);")
    for i, row in enumerate(r for r in summary if r["role"] != "neutral"):
        y = 10 - i
        x, a, b = [4 * row[k] / bound for k in ("delta", "loo_min", "loo_max")]
        color = "teal!80!black" if row["role"] == "child" else "blue!70!black"
        lines.append(
            rf"\node[anchor=east] at (-4.1,{y}) {{{row['model']} / {row['role']}}};"
        )
        lines.append(rf"\draw[{color},line width=1pt] ({a:.5f},{y}) -- ({b:.5f},{y});")
        lines.append(rf"\fill[{color}] ({x:.5f},{y}) circle (2pt);")
    (PAPER / "contrasts.tex").write_text(
        "\n".join(lines + [r"\end{tikzpicture}"]) + "\n"
    )


if __name__ == "__main__":
    main()
