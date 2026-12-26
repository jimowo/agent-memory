"""Offline RC27 provenance checks and retry ceiling calculation. No model calls."""

import json
import sys
from collections import Counter
from pathlib import Path

from .blind023 import read
from .rsi import POLICY, cycle, read_inputs

WORK = Path(".cache/rc027")
OUT = Path("benchmarks/results/v027")
STAGES = (
    "dense",
    "pool",
    "reranked",
    "ranking",
    "initial",
    "injected",
    "evidence",
    "citations",
)
COMPARE = (
    "graph",
    "dense",
    "pool",
    "reranked",
    "ranking",
    "initial",
    "answer",
    "refused",
    "evidence",
    "citations",
    "usage",
    "score",
)


def budget():
    policy = json.loads(POLICY.read_text(encoding="utf8"))
    rows = read_inputs(policy)
    plan = cycle(rows, policy)["plan"]
    cap = plan["max_extra_tokens"]
    prompts = {}
    for r in rows:
        s = r[policy["baseline"]]
        if s["length"] and s["grade"] == "E":
            # Frozen reader payload: exactly 1,200 completion tokens for these empty responses.
            prompts[str(r["index"])] = s["tokens"] - 1200
    if len(prompts) != plan["target_count"] or min(prompts.values()) <= 0:
        raise ValueError("unexpected truncations")
    n = len(prompts)
    ceiling = {
        str(k): sum(prompts.values()) + n * k for k in plan["compare_output_caps"]
    }
    return {
        "prompts": prompts,
        "count": n,
        "input_tokens": sum(prompts.values()),
        "calls_allowed": plan["max_extra_calls"],
        "tokens_allowed": cap,
        "max_tokens_per_arm": ceiling,
        "excess": {k: max(0, v - cap) for k, v in ceiling.items()},
        "both_arms_calls": n * len(ceiling),
        "both_arms_tokens": sum(ceiling.values()),
        "max_shared_output_cap": (cap - sum(prompts.values())) // n,
        "provider_calls": 0,
    }


def validate(b, t):
    if b["id"] != t["id"] or "error" in b or "error" in t:
        raise ValueError("unpaired replay")
    trace = t["tracking"]
    paths = trace["stages"]
    if trace["call_id"] != t["call_id"] or trace["usage"] != t["usage"]:
        raise ValueError("trace identity or usage mismatch")
    if any(paths[k] != t[k] for k in ("evidence", "citations")):
        raise ValueError("output mismatch")
    if not (set(paths["pool"]) == set(paths["reranked"]) == set(paths["ranking"])):
        raise ValueError("dropped rerank IDs")
    if paths["ranking"][: len(paths["initial"])] != paths["initial"]:
        raise ValueError("initial order")
    calls = trace["requests"]
    if (
        list(dict.fromkeys(mid for req in calls for mid in req["ids"]))
        != paths["injected"]
    ):
        raise ValueError("bad injection union")
    if any(
        type(i) is not int or not 1 <= i <= t["turns"]
        for mids in paths.values()
        for i in mids
    ):
        raise ValueError("out-of-range ID")
    dense_only = set(paths["dense"]) - set(paths["graph"])
    return {
        "id": t["id"],
        "score": t["score"],
        "diff": [k for k in COMPARE if b[k] != t[k]],
        "dense_only": {k: len(dense_only.intersection(paths[k])) for k in STAGES},
        "unique_citations": len(set(paths["citations"])),
        "local_only_citations": len(set(paths["citations"]) - set(paths["injected"])),
        "reader_calls": dict(Counter(req["stage"] for req in calls)),
        "finish": dict(Counter(req["finish"] for req in calls)),
    }


def summarize(rows):
    if len(rows) != 500 or len({r["id"] for r in rows}) != 500:
        raise ValueError("expected 500 unique jobs")

    def aggregate(k):
        return dict(sum((Counter(r[k]) for r in rows), Counter()))

    return {
        "n": len(rows),
        "score": sum(r["score"] for r in rows),
        "changed": {k: sum(k in r["diff"] for r in rows) for k in COMPARE},
        "dense_only_pairs": aggregate("dense_only"),
        "dense_only_questions": {
            k: sum(bool(r["dense_only"][k]) for r in rows) for k in STAGES
        },
        "cited_questions": sum(bool(r["unique_citations"]) for r in rows),
        "local_only_citations": sum(r["local_only_citations"] for r in rows),
        "reader_calls": aggregate("reader_calls"),
        "finish": aggregate("finish"),
    }


def main(build):
    path = OUT / "paired.jsonl"
    if build:
        rows = [
            validate(b, t)
            for b, t in zip(
                read(WORK / "baseline.jsonl"), read(WORK / "tracked.jsonl"), strict=True
            )
        ]
        result = summarize(rows)
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf8", newline="\n"
        )
        for name, obj in (("summary", result), ("budget", budget())):
            (OUT / (name + ".json")).write_text(
                json.dumps(obj, indent=2) + "\n", encoding="utf8", newline="\n"
            )
    for name, obj in (("summary", summarize(read(path))), ("budget", budget())):
        if obj != json.loads((OUT / (name + ".json")).read_text(encoding="utf8")):
            raise ValueError("audit failed: " + name)
        print(name, obj)


if __name__ == "__main__":
    main(sys.argv[1:] == ["--build"])
