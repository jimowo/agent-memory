"""Build/recompute the paired blind report. Default audit requires no private inputs."""

import json
import sys
from collections import Counter

from .blind026 import MODES, OUT, WORK, dataset, load, read, save
from .judge026 import identity
from .score023 import score


def metrics(x, index, grades, checks):
    result = {"id": x["id"], "index": index, "type": x["type"]}
    gold = set(x["supporting_facts"]["title"])
    rows = load(WORK / "predictions" / (x["id"] + ".json"))
    for m in MODES:
        t = rows[m]
        a = t["answer"]
        correct, f1 = score(a, x["answer"])
        key = identity(x["id"], a)
        code = grades[key] if a else "E"
        secondary = checks[key] if a and (not correct or code != "C") else code
        result[m] = {
            "em": correct,
            "f1": f1,
            "grade": code,
            "second": secondary,
            "semantic": int(code == "C"),
            "checked": int(secondary == "C"),
            "agree_correct": int(code == secondary == "C"),
            "all": int(gold <= {x["context"]["title"][j] for j in t["ids"]}),
            "length": int(t["finish"] == "length"),
            "tokens": t["usage"]["total_tokens"],
        }
    result["different_context"] = rows[MODES[0]]["ids"] != rows[MODES[1]]["ids"]
    return result


def costs():
    totals = {}
    for stage in ("reader", "judge", "check", "agent"):
        records = [load(f) for f in (WORK / stage).glob("*.json")]
        totals[stage] = {
            "responses": len(records),
            **{
                k: sum(t["usage"][k] for t in records)
                for k in ("prompt_tokens", "completion_tokens", "total_tokens")
            },
        }
    return totals


def summarize(rows):
    if [r["id"] for r in rows] != load(OUT / "freeze.json")["ids"] or len(rows) != 500:
        raise ValueError("incomplete or reordered data")
    data = {"different_context": sum(r["different_context"] for r in rows)}
    for m in MODES:
        scores = [r[m] for r in rows]
        data[m] = {
            k: round(sum(t[k] for t in scores), 6)
            for k in (
                "all",
                "em",
                "semantic",
                "checked",
                "agree_correct",
                "length",
                "tokens",
            )
        }
        data[m]["f1_percent"] = round(sum(t["f1"] for t in scores) / len(rows) * 100, 3)
        data[m]["strict_misses"] = dict(
            Counter(
                "equivalent"
                if t["semantic"]
                else "empty"
                if t["grade"] == "E"
                else "full_support"
                if t["all"]
                else "missing_support"
                for t in scores
                if not t["em"]
            )
        )
        data[m]["em_only"] = sum(t["em"] and not t["semantic"] for t in scores)
        data[m]["type"] = {}
        for kind in ("bridge", "comparison"):
            subset = [r[m] for r in rows if r["type"] == kind]
            data[m]["type"][kind] = {
                "n": len(subset),
                **{k: sum(t[k] for t in subset) for k in ("all", "em", "semantic")},
            }
    for key in ("all", "em", "semantic", "checked"):
        data[key] = {
            name: [
                r["index"] for r in rows if r[MODES[1]][key] - r[MODES[0]][key] == value
            ]
            for name, value in (("gain", 1), ("loss", -1))
        }
    return data


def main(build):
    if build:
        grades = load(WORK / "grades.json")
        checks = load(WORK / "checks.json")
        rows = [metrics(x, i, grades, checks) for i, x in enumerate(dataset()[0], 100)]
        (OUT / "qa.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf8", newline="\n"
        )
        save(OUT / "qa.json", summarize(rows))
        save(OUT / "cost.json", costs())
    data = summarize(read(OUT / "qa.jsonl"))
    if data != load(OUT / "qa.json"):
        raise ValueError("aggregate mismatch")
    print(data)
    agents = load(OUT / "agents.json")
    for kind, n in (("git", 8), ("tests", 15)):
        items = [a for a in agents if a["task"] == kind]
        if len({a["id"] for a in items}) != n or len(items) != n:
            raise ValueError("incomplete tasks")
        print(
            kind,
            n,
            sum(a["expected"] for a in items),
            {m: sum(a[m]["win"] for a in items) for m in ("model", "local")},
        )
    cost = load(OUT / "cost.json")
    print(cost)
    print(
        "total",
        sum(t["responses"] for t in cost.values()),
        sum(t["total_tokens"] for t in cost.values()),
    )


if __name__ == "__main__":
    main(sys.argv[1:] == ["--build"])
