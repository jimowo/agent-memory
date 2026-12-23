"""Offline paired comparisons. Only Mem0 outputs share memo-field's scoring protocol."""

import argparse
import csv
import json
from hashlib import sha256
from math import comb
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"
LOOM_SHA = "6dc94e87ffdb44e7e758d8065fa80342503a650d3ab2f5de7de9b68866b8e628"


def index(records, key="id"):
    records = list(records)
    result = {r[key]: r for r in records}
    if len(records) != 500 or len(result) != 500:
        raise ValueError("expected 500 unique question IDs")
    return result


def read(path):
    return index(map(json.loads, (RESULTS / path).read_bytes().splitlines()))


def paired(ours, scores, same_judge):
    if ours.keys() != scores.keys() or set(scores.values()) != {0, 1}:
        raise ValueError("invalid alignment or labels")
    wins = [i for i, r in ours.items() if r["score"] > scores[i]]
    losses = [i for i, r in ours.items() if r["score"] < scores[i]]
    n = len(wins) + len(losses)
    stats = {}
    for group in ["all", "absent", *sorted({r["category"] for r in ours.values()})]:
        ids = [
            i
            for i, r in ours.items()
            if group == "all"
            or group == r["category"]
            or (group == "absent" and r["absent"])
        ]
        stats[group] = dict(
            n=len(ids),
            memo=sum(ours[i]["score"] for i in ids),
            other=sum(scores[i] for i in ids),
            memo_only=sum(i in wins for i in ids),
            other_only=sum(i in losses for i in ids),
        )
    result = dict(
        same_judge=same_judge, groups=stats, memo_only=wins, other_only=losses
    )
    if same_judge:
        result["mcnemar_p"] = min(
            1,
            2 * sum(comb(n, k) for k in range(min(len(wins), len(losses)) + 1)) / 2**n,
        )
    return result


def compare(loom=None):
    ours = read("v016/paired.jsonl")
    mem0 = read("comparison/v012/paired500.jsonl")
    if ours.keys() != mem0.keys() or any(
        (r["category"], r["absent"]) != (mem0[i]["category"], mem0[i]["abstention"])
        for i, r in ours.items()
    ):
        raise ValueError("mismatched categories")
    results = {}
    for name in ["gpt5", "parasail_120b", "gemma4_31b", "llama4_maverick"]:
        results["mem0_" + name] = paired(
            ours, {i: r["score"][name] for i, r in mem0.items()}, True
        )
    if loom:
        if sha256(loom.read_bytes()).hexdigest() != LOOM_SHA:
            raise ValueError("wrong Loom CSV revision")
        with loom.open(encoding="utf8", newline="") as f:
            records = list(csv.DictReader(f))
        for arm in ["ask", "reader_gpt5_k200"]:
            rows = index((r for r in records if r["arm"] == arm), "question_id")
            labels = {"CORRECT": 1, "WRONG": 0}
            if any(ours[i]["category"] != r["question_type"] for i, r in rows.items()):
                raise ValueError("mismatched Loom categories")
            results["loom_" + arm] = paired(
                ours, {i: labels[r["judge_label"]] for i, r in rows.items()}, False
            )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loom", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    results = compare(args.loom)
    if args.save:
        args.save.write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf8", newline="\n"
        )
    for name, r in results.items():
        print(name, r["groups"]["all"], r["groups"]["absent"], r.get("mcnemar_p"))
