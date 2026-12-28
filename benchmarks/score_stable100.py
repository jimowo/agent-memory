"""Aggregate published records without private data or model access."""

import json
from pathlib import Path

from .compare_systems import read
from .experiment_store import require
from .run032 import store

OUT = Path(__file__).parent / "results/stable100"


def rows(key, count):
    records = json.loads((OUT / (key + ".json")).read_bytes())
    require(len(records) == len({(x["id"], x.get("mode")) for x in records}) == count)
    return records


def retrieval(items, modes):
    usable = [r for r in items if "skip" not in r]
    results = {
        "total": len(items),
        "valid": len(usable),
        "shortened": sum(bool(r.get("shortened")) for r in usable),
    }
    for m in modes:
        require(
            all(
                len(r[m]) == len(usable[0][m])
                and all(0 <= n <= r["n"] for n in r[m])
                and r[m] == sorted(r[m])
                for r in usable
            )
        )
        results[m] = {}
        for i in range(len(usable[0][m])):
            results[m][str(5 + 5 * i)] = {
                "any": sum(r[m][i] > 0 for r in usable),
                "complete": sum(r[m][i] == r["n"] for r in usable),
                "macro_recall": round(
                    sum(r[m][i] / r["n"] for r in usable) / len(usable), 6
                ),
            }
    return results


def score():
    data = rows("lme", 1000)
    mem = read("comparison/v012/paired500.jsonl")
    d = {r["id"]: r for r in data if r["mode"] == "default"}
    s = {r["id"]: r for r in data if r["mode"] == "selective"}
    require(d.keys() == s.keys() == mem.keys())
    require(
        all(
            r["mem0"] == mem[r["id"]]["score"]["gpt5"]
            and r["absent"] == mem[r["id"]]["abstention"]
            and r["score"] in (0, 1)
            for r in data
        )
    )
    lme = {}
    for group in ["all", "absent", *sorted({r["cat"] for r in data})]:
        keys = [
            i
            for i, x in s.items()
            if group == "all"
            or x["cat"] == group
            or (group == "absent" and x["absent"])
        ]
        lme[group] = {
            "n": len(keys),
            "default": sum(d[i]["score"] for i in keys),
            "selective": sum(s[i]["score"] for i in keys),
            "mem0": sum(s[i]["mem0"] for i in keys),
            "wins": sum(s[i]["score"] > s[i]["mem0"] for i in keys),
            "losses": sum(s[i]["score"] < s[i]["mem0"] for i in keys),
            "recovered": sum(s[i]["score"] > d[i]["score"] for i in keys),
            "regressed": sum(s[i]["score"] < d[i]["score"] for i in keys),
        }
    hot = rows("hotpot", 500)
    result = {
        "lme": lme,
        "hotpot_qa": {
            m: {
                k: sum(r[m + "_qa"][k] for r in hot)
                for k in ("em", "semantic", "checked")
            }
            for m in ("atomic", "entity_alias")
        },
        "hotpot": retrieval(hot, ("classic", "graph", "atomic", "entity_alias")),
    }
    for name, n in (("locomo", 1540), ("beam", 400), ("zh", 40)):
        items = rows(name, n)
        result[name] = retrieval(items, ("classic", "graph"))
        result[name + "_categories"] = {
            cat: retrieval([x for x in items if x["cat"] == cat], ("classic", "graph"))
            for cat in sorted({r["cat"] for r in items if "skip" not in r})
        }
    return result


if __name__ == "__main__":
    report = score()
    store(OUT / "summary.json", report)
    for k in ("lme", "hotpot_qa", "hotpot", "locomo", "beam", "zh"):
        print(k, report[k] if k != "lme" else report[k]["all"])
