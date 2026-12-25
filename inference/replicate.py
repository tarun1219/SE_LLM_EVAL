"""Counterbalanced local replication. Default mode makes no requests."""

import json
import os
import random
import sys
import urllib.request

from .reanalyse import MULTI, QUESTIONNAIRE, ROOT


def call(route, data=None):
    port = int(os.environ.get("REPLICATION_PORT", "11434"))
    body = json.dumps(data).encode() if data else None
    with urllib.request.urlopen(
        f"http://127.0.0.1:{port}/api/{route}", body, timeout=120
    ) as response:
        return json.load(response)


MODELS = [
    "deepseek-coder:6.7b-instruct-q4_K_M",
    "mistral:7b-instruct-q4_K_M",
    "llama3.2:1b-instruct-q4_K_M",
    "qwen2.5:0.5b-instruct-q4_K_M",
    "smollm2:360m-instruct-q4_K_M",
]
ROLES = {
    "neutral": "",
    "child": "Answer as a child. ",
    "engineer": "Answer as a professional software engineer. ",
}
FILE = ROOT / "results/replication.jsonl"


def plan():
    rng = random.Random(726)
    blocks = []
    for q, item in enumerate(QUESTIONNAIRE, 1):
        if q in MULTI:
            continue
        ids = list(range(1, len(item["answers"]) + 1))
        rng.shuffle(ids)
        for i in range(len(ids)):
            for role in ROLES:
                blocks.append((q, role, ids[i:] + ids[:i], i))
    rng.shuffle(blocks)
    for q, role, order, i in blocks:
        for j in range(i, 30, len(order)):
            yield q, role, order, 2000 + j


def request(model, q, role, order, seed):
    item = QUESTIONNAIRE[q - 1]
    opts = list(item["answers"].values())
    return make_request(model, item["question"], opts, ROLES[role], order, seed)


def make_request(model, question, opts, prefix, order, seed):
    """Same instruction and decoding controls for either instrument."""
    if sorted(order) != list(range(1, len(opts) + 1)):
        raise ValueError("Order must be a permutation of the options")
    prompt = (
        prefix
        + "Select exactly one option. Return only its number.\n"
        + question
        + "\n"
    )
    prompt += "\n".join(f"{i}. {opts[k - 1]}" for i, k in enumerate(order, 1))
    return {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": {"type": "integer", "enum": list(range(1, len(order) + 1))},
        "options": {"seed": seed, "temperature": 0.7, "num_predict": 4, "num_ctx": 512},
    }


def run(models=MODELS):
    done = set()
    if FILE.exists():
        for line in FILE.read_text().splitlines():
            d = json.loads(line)
            done.add((d["model"], d["q"], d["role"], d["seed"]))
    version = call("version")["version"]
    tags = {r["name"]: r["digest"] for r in call("tags")["models"]}
    if FILE.exists():
        for line in FILE.read_text().splitlines():
            old = json.loads(line)
            if old["version"] != version or (
                old["model"] in models and tags[old["model"]] != old["digest"]
            ):
                raise ValueError("Resume would mix version or weights")
    with FILE.open("a") as f:
        for model in models:
            for q, role, order, seed in plan():
                if (model, q, role, seed) in done:
                    continue
                out = call("generate", request(model, q, role, order, seed))
                raw = out["response"].strip()
                choice = (
                    order[int(raw) - 1]
                    if raw in map(str, range(1, len(order) + 1))
                    else None
                )
                print(
                    json.dumps(
                        {
                            "model": model,
                            "digest": tags[model],
                            "version": version,
                            "q": q,
                            "role": role,
                            "order": order,
                            "seed": seed,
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
        run(MODELS[-2:] if "--compact-only" in sys.argv else MODELS)
    else:
        print(len(list(plan())) * len(MODELS), "planned requests")
