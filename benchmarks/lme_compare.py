"""Compare completed predictions with frozen outputs, outside the inference process."""

import argparse
import json
import hashlib
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent / "results"


def rows(path):
    records = list(map(json.loads, path.read_bytes().splitlines()))
    mapping = {r["id"]: r for r in records}
    if len(mapping) != len(records):
        raise ValueError(f"duplicate ID in {path}")
    return mapping


def compare(file):
    actual = rows(file)
    old = rows(ROOT / "v014/long/results.jsonl")
    if (
        len(actual) != 500
        or actual.keys() != old.keys()
        or any("error" in x for x in actual.values())
    ):
        raise ValueError("need all 500 completed results")
    graphs = rows(ROOT / "v010/longmem/graph.jsonl")
    hybrid = (
        rows(ROOT / "v011/hybrid.jsonl")
        | rows(ROOT / "v011/audit/hybrid.jsonl")
        | rows(ROOT / "comparison/v012/hybrid.jsonl")
    )
    ranks = rows(ROOT / "v012/ranks.jsonl")
    reads = rows(ROOT / "v012/results.jsonl")
    extra = rows(ROOT / "comparison/v012/extra.jsonl")
    matches = Counter()
    totals = Counter()
    calls = Counter()
    summary = []
    for i, r in actual.items():
        o = old[i]
        prior = o["correct"]["B"]
        baseline = o["correct"]["liteFTP"]
        checks = {
            "graph": graphs[i]["refs"],
            "dense": hybrid[i]["dense"],
            "pool": (ranks[i] if i in ranks else extra[i])["pool"],
            "initial": (
                reads[i]["rows"]["AR"] if i in reads else extra[i]["ARS"]["raw"]
            )["refs"],
            "prior": o["answers"]["B"],
            "answer": o["answers"]["liteFTP"],
            "score": baseline,
            "scan": o["lite_scan"],
        }
        if i in ranks:
            checks["ranking"] = ranks[i]["expanded"]
        diff = [k for k, v in checks.items() if r[k] != v]
        totals.update(checks.keys())
        matches.update(k for k in checks if k not in diff)
        calls.update(r["usage"]["calls"])
        summary.append(
            dict(
                id=i,
                category=r["category"],
                absent=i.endswith("_abs"),
                turns=r["turns"],
                ars=prior if "prior" not in diff else None,
                baseline=baseline,
                score=r["score"],
                refused=r["refused"],
                changed=r["answer"] != r["prior"],
                scan=r["scan"],
                differences=diff,
                answer_hash=hashlib.sha256(r["answer"].encode()).hexdigest(),
            )
        )
    stats = {
        "input_sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        "turns": sum(r["turns"] for r in summary),
        "calls": dict(calls),
        "judge_calls": sum(r["judge_calls"] for r in actual.values()),
        "review_fallbacks": sum(r["review_fallback"] for r in actual.values()),
        "seconds_median": median(r["seconds"] for r in actual.values()),
        "seconds_p95": sorted(r["seconds"] for r in actual.values())[474],
        "matched": {k: [matches[k], v] for k, v in totals.items()},
    }
    for name in [
        "all",
        "answerable",
        "absent",
        *sorted({r["category"] for r in summary}),
    ]:
        group = [
            r
            for r in summary
            if name == "all"
            or name == r["category"]
            or name == ("absent" if r["absent"] else "answerable")
        ]
        stats[name] = dict(
            n=len(group),
            correct=sum(r["score"] for r in group),
            refused=sum(r["refused"] for r in group),
            scanned=sum(r["scan"] for r in group),
            changed=sum(r["changed"] for r in group),
            gains=sum(r["ars"] == 0 and r["score"] == 1 for r in group),
            losses=sum(r["ars"] == 1 and r["score"] == 0 for r in group),
        )
    return stats, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    stats, summary = compare(args.file)
    print(json.dumps(stats))
    if args.save:
        args.save.mkdir(parents=True, exist_ok=True)
        (args.save / "summary.json").write_text(
            json.dumps(stats, indent=2) + "\n", encoding="utf8", newline="\n"
        )
        (args.save / "paired.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in summary),
            encoding="utf8",
            newline="\n",
        )
