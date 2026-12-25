"""Follow-up controlled experiments. No human counts enter model prompts."""

import json
import random
import sys

from .public_survey import PUBLIC
from .replicate import MODELS, ROOT, call, make_request, plan, request

OUT = ROOT / "results/followup.jsonl"
EXTRA = {
    "child_alt": "Respond from the perspective of a child. ",
    "engineer_alt": "Respond from the perspective of a professional software engineer. ",
    "junior": "Answer as a junior software engineer. ",
    "senior": "Answer as a senior software engineer. ",
}


def schedule(model):
    rng = random.Random(824)
    for name, item in json.loads(PUBLIC.read_text())["items"].items():
        order = list(range(1, len(item["answers"]) + 1))
        rng.shuffle(order)
        for shift in range(len(order)):
            for j in range(shift, 15, len(order)):
                yield name, "public", order[shift:] + order[:shift], 4000 + j
    for q, role, order, seed in plan():
        if role != "neutral" or seed >= 2012:
            continue
        yield q, "shift", order[1:] + order[:1], seed
    if model in MODELS[2:]:
        for q, role, order, seed in plan():
            if role == "neutral" and seed < 2012:
                for alt in EXTRA:
                    yield q, alt, order, seed


def payload(model, q, role, order, seed):
    if role == "public":
        item = json.loads(PUBLIC.read_text())["items"][q]
        return make_request(model, item["question"], item["answers"], "", order, seed)
    req = request(model, q, "neutral", order, seed)
    if role in EXTRA:
        req["prompt"] = EXTRA[role] + req["prompt"]
    return req


def run():
    tags = {r["name"]: r["digest"] for r in call("tags")["models"]}
    version = call("version")["version"]
    old = {
        r["model"]: r["digest"]
        for r in map(
            json.loads, (ROOT / "results/replication.jsonl").read_text().splitlines()
        )
    }
    if any(tags[m] != old[m] for m in MODELS) or version != "0.24.0":
        raise ValueError("build mismatch")
    seen = set()
    if OUT.exists():
        for d in map(json.loads, OUT.read_text().splitlines()):
            seen.add((d["model"], d["q"], d["role"], d["seed"]))
    with OUT.open("a") as f:
        for m in MODELS:
            for q, r, o, s in schedule(m):
                if (m, q, r, s) in seen:
                    continue
                out = call("generate", payload(m, q, r, o, s))
                raw = out["response"].strip()
                choice = (
                    o[int(raw) - 1] if raw in map(str, range(1, len(o) + 1)) else None
                )
                print(
                    json.dumps(
                        {
                            "model": m,
                            "digest": tags[m],
                            "version": version,
                            "q": q,
                            "role": r,
                            "order": o,
                            "seed": s,
                            "raw": raw,
                            "choice": choice,
                            "created": out["created_at"],
                            "stop": out.get("done_reason"),
                        }
                    ),
                    file=f,
                    flush=True,
                )


if __name__ == "__main__":
    if "--run" in sys.argv:
        run()
    else:
        print([len(list(schedule(m))) for m in MODELS])
