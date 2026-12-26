"""Verify the published paired metrics without accessing raw prompts or models."""

import json
import sys
from pathlib import Path

from .experiment_store import digest, journal, require
from .memory030 import OUT as PREVIOUS
from .memory030 import sha
from .scheduler031 import metrics, select

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results/v031"


def load(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


def audit():
    m = load("manifest")
    data = load("paired")
    calls = load("calls")
    previous = json.loads((PREVIOUS / "summary.json").read_bytes())
    require(m["parent"] == previous["parent"] and m["proposals"] == previous["next"])
    require(sha(ROOT / "protocol031.md") == m["protocol"])
    require(all(sha(ROOT / name) == v for name, v in m["code"].items()))
    arms = ["base", *[r["action"] for r in m["proposals"]]]
    risks = set(previous["losses"] + previous["gains"])
    require(
        {r["id"] for r in data if r["risk"]} == risks
        and all(r["risk"] for r in data[: len(risks)])
    )
    require(len(data) == 80 and len({r["id"] for r in data}) == 80)
    for ds in ("lme", "beam"):
        for cat, n in (("multi", 10), ("time", 10), ("preference", 20)):
            require(
                sum(r["id"].startswith(ds + ":") and r["cat"] == cat for r in data) == n
            )
    for r in data:
        require(not r["base"]["changed"])
        require(sum(r[k]["changed"] for k in arms) <= 1)
        for k in arms:
            if not r[k]["changed"]:
                require(r[k] == r["base"])
    result = select(data, arms, [r["id"] for r in data])
    require(result["status"] == "complete" and result == load("summary"))
    require(
        len(calls) <= m["budget"]["calls"]
        and sum(c["charge"] for c in calls) <= m["budget"]["tokens"]
    )
    require(all(r["state"] in ("done", "failed", "unknown") for r in calls))
    require([r["id"] for r in calls] == list(range(1, len(calls) + 1)))
    readers = [
        (c["charge"], c["elapsed"])
        for c in calls
        if c["kind"] == "reader" and c["state"] == "done"
    ]
    actual = [
        (r[k]["tokens"], r[k]["ms"])
        for r in data
        for k in arms
        if k == "base" or r[k]["changed"]
    ]
    require(sorted(actual) == sorted(readers))
    pre = load("preflight")
    require(pre["winner"] is None and pre["selected"] == "base")
    total = calls + pre["attempts"]
    require(len(total) <= 380 and sum(c["charge"] for c in total) <= 2_000_000)
    for k in arms:
        for cat, items in [
            ("all", data),
            ("risk", data[: len(risks)]),
            ("rest", data[len(risks) :]),
            *[
                (name, [r for r in data if r["cat"] == name])
                for name in ("multi", "time", "preference")
            ],
        ]:
            t = metrics(items, k)
            print(
                k,
                cat,
                t["n"],
                t["correct"],
                t["wrong"],
                t["refused"],
                t["invalid"],
                t["tokens"],
                t["p95_ms"],
                t["lost"],
                t["gained"],
            )
    print(
        "total attempts",
        len(total),
        "charged or reserved",
        sum(c["charge"] for c in total),
    )
    print("front", result["front"], "winner", result["winner"])
    return result


def record():
    result = audit()
    m = load("manifest")
    with journal() as store:
        history = {r["id"]: r for r in store.history()}
        for proposal in m["proposals"]:
            parent = proposal["id"]
            name = proposal["action"]
            source = history[parent]
            require(
                source["decision"] == "proposed" and source["spec"]["action"] == name
            )
            spec = dict(
                source["spec"],
                inputs=m["sample"],
                code=digest(m["code"]),
                protocol=m["protocol"],
                evidence=m["parent"],
            )
            row = result["metrics"][name]
            failures = list(row["violations"])
            status = (
                "reject"
                if failures
                else ("validate" if result["winner"] == name else "hold")
            )
            key = store.record(
                spec,
                source="v031",
                source_hash=sha(OUT / "summary.json"),
                decision=status,
                failures=failures,
                losses=row["lost"],
                gains=row["gained"],
                budget={"calls": row["n"], "tokens": row["tokens"]},
                parent=parent,
            )
            print(name, status, key)
            if status == "reject":
                require(store.propose(spec, key)["decision"] == "blocked_duplicate")


if __name__ == "__main__":
    if sys.argv[1:] == ["--record"]:
        record()
    else:
        audit()
