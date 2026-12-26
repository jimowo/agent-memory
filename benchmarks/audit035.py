"""Validate published v0.35 paired results without models or private caches."""

from collections import Counter
from dataclasses import asdict

from .run035 import (
    ARMS,
    BASE,
    LIMITS,
    OUT,
    ROOT,
    Budget,
    digest,
    read,
    require,
    select,
    sha,
    store,
)


def audit():
    freeze = read(OUT / "freeze.json")
    require(
        freeze["parent"] == BASE
        and all(sha(ROOT / f) == h for f, h in freeze["locked"].items())
    )
    require(all(sha(ROOT / "benchmarks" / f) == h for f, h in freeze["code"].items()))
    require(
        freeze["patch"] == digest((OUT / "candidate.patch").read_text(encoding="utf8"))
    )
    require(freeze["review"] == sha(OUT / "review.json"))
    review = read(OUT / "review.json")
    groups = {}
    costs = {}
    for name, (n, c, t, s) in LIMITS.items():
        data = read(OUT / (name + ".json"))
        manifest = data["manifest"]
        require(
            manifest["freeze"] == digest(freeze)
            and manifest["budget"] == asdict(Budget(calls=c, tokens=t, seconds=s))
        )
        rows = groups[name] = data["paired"]
        require(
            len(rows) == n
            and select(rows, ARMS, [r["id"] for r in rows]) == data["decision"]
            and data["decision"]["status"] == "complete"
        )
        require(
            all(
                0 <= r["extra"] <= 2 and (not r["extra"] or r["both"]["changed"])
                for r in rows
            )
        )
        if name != "blind":
            previous = {
                r["id"]: r
                for r in read(
                    OUT.parent
                    / "v034"
                    / ("full.json" if name == "full" else "blind.json")
                )["paired"]
            }
            require(all(r["base"] == previous[r["id"]]["base"] for r in rows))
        calls = data["calls"]
        tokens = sum(x["charge"] for x in calls)
        require(
            len(calls) <= c
            and tokens <= t
            and all(
                x["state"] == "done" and x["charge"] > 0 and x["id"] == i
                for i, x in enumerate(calls, 1)
            )
        )
        costs[name] = {
            "calls": len(calls),
            "reader": sum(x["kind"] == "reader" for x in calls),
            "tokens": tokens,
            "hash": digest(data),
        }
    require(
        {x["id"] for x in review} == {r["id"] for r in groups["replay"]}
        and len(review) == 20
    )
    for cat in ("contradiction_resolution", "information_extraction"):
        groups[cat] = [r for r in groups["blind"] if r["cat"] == cat]
        require(
            len(groups[cat]) == 20 and all(r["id"].endswith("-1") for r in groups[cat])
        )
    results = {
        k: select(rows, ARMS, [x["id"] for x in rows]) for k, rows in groups.items()
    }
    failures = {}
    for arm in ARMS[1:]:
        errors = [
            k + "_" + v
            for k, data in results.items()
            for v in data["metrics"][arm]["violations"]
        ]
        for k in ("replay", "contradiction_resolution"):
            m = results[k]["metrics"]
            if m[arm]["correct"] <= m["base"]["correct"]:
                errors.append(k + "_no_gain")
        failures[arm] = errors
    return {
        "diagnosis": dict(Counter(x["reason"] for x in review)),
        "groups": results,
        "costs": costs,
        "extra_cases": {
            k: sum(r["extra"] > 0 for r in rows) for k, rows in groups.items()
        },
        "failures": failures,
        "selected": "base",
        "promotion": False,
    }


if __name__ == "__main__":
    report = audit()
    store(OUT / "summary.json", report)
    for k, data in report["groups"].items():
        print(
            k,
            [
                (
                    x["correct"],
                    x["wrong"],
                    x["refused"],
                    x["invalid"],
                    x["changed"],
                    x["tokens"],
                    x["lost"],
                    x["gained"],
                )
                for x in data["metrics"].values()
            ],
        )
    print(report["costs"], report["extra_cases"], report["failures"])
