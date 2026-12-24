"""Paired accuracy, support coverage and incremental inference usage for v0.20."""

import json
import sys
from collections import Counter
from pathlib import Path

from memo_field.facts import MODES

from .fusion_audit import gold
from .fusion_compare import read
from .lme_vectors import CACHE


def audit(folder, reference):
    data = json.loads((CACHE / "lme_s.json").read_bytes())
    ids = {x["question_id"] for x in data}
    if len(ids) != 500 or len(data) != 500:
        raise ValueError("incomplete corpus")
    base = read(reference, ids)
    annotations = {x["question_id"]: gold(x) for x in data}
    result = {}
    for mode in MODES:
        rows = read(folder / f"{mode}.jsonl", ids)
        stats = Counter()
        flips = {"gained": [], "lost": []}
        for i, r in sorted(rows.items()):
            b = base[i]
            if b["initial"] != r["initial"] or b["ranking"] != r["ranking"]:
                raise ValueError("retrieval drift")
            if mode == "off" and (
                b["answer"] != r["answer"] or b["score"] != r["score"]
            ):
                raise ValueError("baseline drift")
            delta = r["score"] - b["score"]
            if delta:
                flips["gained" if delta > 0 else "lost"].append(i)
            trace = r["facts"]
            calls = sum(r["usage"]["calls"].values()) - sum(
                b["usage"]["calls"].values()
            )
            if calls != len(r["fact_usage"]):
                raise ValueError("incomplete usage logging")
            if trace.get("status") == "accepted" and not (
                r["citations"] and set(r["citations"]) <= set(r["evidence"])
            ):
                raise ValueError("invalid citations")
            negative = i.endswith("_abs")
            stats.update(
                correct=r["score"],
                negative_errors=int(negative and not r["score"]),
                positive_refusals=int(not negative and r["refused"]),
                extra_calls=calls,
                changed=int(r["answer"] != b["answer"]),
                second_read=int(trace.get("rounds") == 2),
                initially_incomplete=int(
                    bool(annotations[i] - set(b["initial"])) and not b["score"]
                ),
            )
            for u in r["fact_usage"]:
                stats.update(
                    prompt=u.get("prompt_tokens", 0),
                    completion=u.get("completion_tokens", 0),
                    tokens=u.get("total_tokens", 0),
                    unknown=int("total_tokens" not in u),
                )
        result[mode] = {**stats, **flips}
    return result


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]), sys.argv[2]), indent=2))
