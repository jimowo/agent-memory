"""Compare scored runs by question ID. No gold labels enter the QA pipeline."""

import json
import sys
from collections import Counter
from pathlib import Path

from memo_field.events import MODES

from .fusion_audit import gold
from .fusion_compare import read
from .lme_vectors import CACHE


def compare(folder):
    data = json.loads((CACHE / "lme_s.json").read_bytes())
    ids = {x["question_id"] for x in data}
    if len(ids) != 500:
        raise ValueError("invalid corpus")
    runs = {mode: read(folder / f"{mode}.jsonl", ids) for mode in MODES}
    baseline = runs["off"]
    summary = {}
    previous = baseline
    for mode, rows in runs.items():
        total = Counter()
        flips = {"gained": [], "lost": []}
        for i, r in sorted(rows.items()):
            b = baseline[i]
            if r["initial"] != b["initial"] or r["ranking"] != b["ranking"]:
                raise ValueError("retrieval drift")
            if r["score"] != b["score"]:
                flips["gained" if r["score"] else "lost"].append(i)
            total.update(
                correct=r["score"],
                negative_errors=int(i.endswith("_abs") and not r["score"]),
                prev_gain=int(r["score"] > previous[i]["score"]),
                prev_loss=int(r["score"] < previous[i]["score"]),
                extra_calls=sum(r["usage"]["calls"].values())
                - sum(b["usage"]["calls"].values()),
                changed=int(r["answer"] != b["answer"]),
            )
            if r.get("events"):
                total[r["events"]["status"]] += 1
        summary[mode] = {**total, **flips}
        previous = rows
    return summary


def losses(base, combo):
    data = json.loads((CACHE / "lme_s.json").read_bytes())
    ids = {x["question_id"] for x in data}
    a, b = read(base, ids), read(combo, ids)
    out = {}
    for x in data:
        i = x["question_id"]
        if a[i]["score"] <= b[i]["score"]:
            continue
        g = gold(x)
        out[i] = {stage: len(g - set(b[i][stage])) for stage in ["pool", "initial"]}
        out[i]["base_missing"] = len(g - set(a[i]["initial"]))
        out[i]["prior_changed"] = b[i]["prior"] != b[i]["answer"]
    return out


if __name__ == "__main__":
    print(
        json.dumps(
            compare(Path(sys.argv[1])) if len(sys.argv) == 2 else losses(*sys.argv[1:]),
            indent=2,
        )
    )
