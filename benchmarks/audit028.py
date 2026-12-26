"""Build anonymous paired metrics locally, or check the published summary offline."""

import json
import math
import sys
from collections import Counter
from pathlib import Path

from .ablate028 import BASE, WORK, targets
from .trace027 import summarize, validate

OUT = Path("benchmarks/results/v028")
ARMS = ("base", "graph", "recall", "read", "bridge", "parent", "full", "minus")


def require(ok):
    if not ok:
        raise ValueError("inconsistent v0.28 replay")


def build():
    rows = []
    checked = []
    for i, line in enumerate(BASE.open(encoding="utf8"), 1):
        old = json.loads(line)

        def load(arm, i=i, old=old):
            r = json.loads((WORK / f"{arm}-{i}.json").read_bytes())
            require(r["id"] == old["id"] and r["score"] in (0, 1))
            return r

        b = load("base")
        checked.append(validate(old, b))
        require(old["tracking"]["stages"] == b["tracking"]["stages"])
        ids = targets(old)
        if not ids:
            continue
        s = b["tracking"]["stages"]
        row = {
            "index": i,
            "category": b["category"],
            "targets": len(ids),
            "active": len(set(ids) & set(b["parents"])),
            "paths": len(b["edges"]),
        }
        for arm in ARMS:
            r = load(arm)
            if arm in ("full", "minus"):
                require(
                    r["evidence"]
                    == [k for k in b["evidence"] if arm == "full" or k not in ids]
                )
            else:
                stages = r["tracking"]["stages"]
                require(
                    r["targets"] == ids
                    if arm != "parent"
                    else r["targets"] == ([b["edges"][0][-2]] if b["edges"] else [])
                )
                if arm == "read":
                    require(
                        stages["ranking"] == s["ranking"]
                        and not set(ids) & set(stages["injected"])
                    )
                if arm == "recall":
                    require(
                        not set(ids) & set(stages["dense"])
                        and s["graph"] == stages["graph"]
                    )
                if arm == "graph":
                    require(not stages["dense"])
                if arm in ("bridge", "parent"):
                    require(
                        not any(
                            set(path[:-1]) & set(r["targets"]) for path in r["edges"]
                        )
                    )
                row[arm + "_injected"] = len(set(ids) & set(stages["injected"]))
                row[arm + "_graph_changed"] = s["graph"] != stages["graph"]
                row[arm + "_path_changed"] = b["edges"] != r["edges"]
            row[arm] = {
                "score": r["score"],
                "refused": r["refused"],
                "calls": sum(r["usage"]["calls"].values()),
                "judge": r["judge_calls"],
                "tokens": r["usage"]["known_tokens"],
                "unknown": r["usage"]["unknown_usage"],
            }
        row["single"] = []
        for j, mid in enumerate(ids):
            one = load(f"single{j}" if len(ids) > 1 else "minus")
            require(one["evidence"] == [a for a in b["evidence"] if a != mid])
            row["single"].append(one["score"])
        rows.append(row)
    reg = summarize(checked)
    require(not any(reg["changed"].values()))
    OUT.mkdir(exist_ok=True)

    def dump(name, data):
        (OUT / name).write_text(
            "".join(json.dumps(x) + "\n" for x in data), encoding="utf8", newline="\n"
        )

    dump("paired.jsonl", rows)
    dump(
        "regression.jsonl",
        [{"id": r["id"], "score": r["score"], "diff": r["diff"]} for r in checked],
    )
    dump(
        "cost.jsonl",
        [
            {"model": c["model"], "tokens": c.get("tokens"), "seconds": c["seconds"]}
            for file in sorted(WORK.glob("calls-*.jsonl"))
            for line in file.read_text().splitlines()
            for c in [json.loads(line)]
        ],
    )


def audit():
    def read(name):
        return [json.loads(l) for l in (OUT / name).read_text().splitlines()]

    rows = read("paired.jsonl")
    reg = read("regression.jsonl")
    base = [
        json.loads(l)
        for l in Path("benchmarks/results/v027/paired.jsonl").read_text().splitlines()
    ]
    require(
        len(reg) == len(base) == 500
        and all(
            not r["diff"] and (r["score"], r["id"]) == (b["score"], b["id"])
            for r, b in zip(reg, base)
        )
    )
    require(
        [(r["index"], r["targets"], r["base"]["score"]) for r in rows]
        == [
            (i, r["dense_only"]["citations"], r["score"])
            for i, r in enumerate(base, 1)
            if r["dense_only"]["citations"]
        ]
    )
    result = {
        "correct": sum(r["score"] for r in reg),
        "n": len(rows),
        "targets": sum(r["targets"] for r in rows),
        "active": sum(r["active"] for r in rows),
        "with_paths": sum(bool(r["paths"]) for r in rows),
    }
    for arm in ARMS:
        cohort = [r for r in rows if arm != "parent" or r["paths"]]
        control = "full" if arm == "minus" else "base"
        a = [r[arm] for r in cohort]
        res = {
            "n": len(a),
            "correct": sum(x["score"] for x in a),
            "refused": sum(x["refused"] for x in a),
            "wrong": sum(not x["refused"] and not x["score"] for x in a),
        }
        if arm != "full":
            for k, v in [("lost", 1), ("gained", 0)]:
                res[k] = [
                    r["index"]
                    for r in cohort
                    if r[control]["score"] == v and r[arm]["score"] != v
                ]
        for k in ("calls", "judge", "tokens", "unknown"):
            res[k] = sum(x[k] for x in a)
        if arm not in ("full", "minus"):
            for k in ("injected", "graph_changed", "path_changed"):
                res[k] = sum(bool(r[arm + "_" + k]) for r in cohort)
        result[arm] = res
    singles = [(r["index"], r["full"]["score"], v) for r in rows for v in r["single"]]
    require(len(singles) == result["targets"])
    result["single"] = {
        k: [i for i, b, v in singles if b == score and b != v]
        for k, score in (("lost", 1), ("gained", 0))
    }
    costs = read("cost.jsonl")
    result["live"] = {}
    for m in sorted(Counter(x["model"] for x in costs)):
        c = [x for x in costs if x["model"] == m]
        sec = sorted(x["seconds"] for x in c if x["tokens"] is not None)
        result["live"][m] = {
            "attempts": len(c),
            "tokens": sum(x["tokens"] or 0 for x in c),
            "unknown": len(c) - len(sec),
            "p95": sec[math.ceil(len(sec) * 0.95) - 1] if sec else None,
        }
    return result


if __name__ == "__main__":
    path = OUT / "summary.json"
    if sys.argv[1:] == ["--build"]:
        build()
        path.write_text(
            json.dumps(audit(), indent=2) + "\n", encoding="utf8", newline="\n"
        )
    result = audit()
    require(result == json.loads(path.read_bytes()))
    for k, v in result.items():
        print(k, v)
