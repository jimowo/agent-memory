"""Recompute quality gates offline. --record writes only to the local RSI journal."""

import argparse
import json

from .experiment_store import digest, journal, require
from .run032 import old, select, sha, store
from .worktree032 import BASE, LOCKED, OUT, ROOT


def load(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


def compare(rows):
    result = select(rows, old.ARMS, [r["id"] for r in rows])
    require(result["status"] == "complete")
    return result


def audit():
    freeze, blind = load("freeze"), load("blind_lock")
    require(
        freeze["parent"] == BASE
        and freeze["locked"] == {k: sha(ROOT / k) for k in LOCKED}
    )
    require(
        freeze["patch"] == digest((OUT / "candidate.patch").read_text(encoding="utf8"))
    )
    require(freeze["protocol"] == sha(ROOT / "benchmarks/protocol032.md"))
    require(
        blind["adapter"] == sha(ROOT / "benchmarks/blind032.py")
        and blind["freeze"] == digest(freeze)
    )
    costs = {}
    groups = {}
    for name, lock, n, c, t, s in (
        ("full", freeze, 620, 2200, 8000000, 4200),
        ("blind", blind, 64, 280, 1200000, 1800),
    ):
        data = load(name)
        rows = data["paired"]
        require(len(rows) == n and compare(rows) == data["decision"])
        require(
            data["manifest"]
            == {
                "name": name,
                "freeze": digest(lock),
                "sample": lock["sample"],
                "budget": {"calls": c, "tokens": t, "seconds": s, "attempts": 2},
            }
        )
        calls = data["calls"]
        cost = sum(x["charge"] for x in calls)
        require(0 < len(calls) <= c and 0 < cost <= t)
        require(
            all(
                x["id"] == i
                and x["state"] == "done"
                and x["kind"] in ("reader", "judge")
                and x["charge"] > 0
                for i, x in enumerate(calls, 1)
            )
        )
        costs[name] = {"calls": len(calls), "tokens": cost, "result": digest(data)}
        groups[name] = rows
    prev = load("../v031/paired")
    ids = {r["id"] for r in prev}
    full = groups["full"]
    by = {r["id"]: r for r in full}
    require(len(ids) == 80 and all(by[r["id"]]["base"] == r["base"] for r in prev))
    risk = [r for r in full if r["risk"]]
    require(risk == load("counterexamples") and len(risk) == 8)
    require(
        {(x["id"], x["arm"]) for x in freeze["issues"]}
        == {
            (r["id"], a)
            for r in prev
            for a in old.ARMS[1:]
            if r["base"]["score"] > r[a]["score"]
        }
    )
    require({r["id"] for r in risk} == {x["id"] for x in freeze["issues"]})
    groups.update(
        previous=prev,
        replay=risk,
        paired=[r for r in full if r["id"] in ids],
        rest=[r for r in full if r["id"] not in ids],
    )
    for prefix, n in (("lme", 500), ("beam", 120), ("holdout", 40), ("fixture", 24)):
        groups[prefix] = [
            r for r in full + groups["blind"] if r["id"].startswith(prefix + ":")
        ]
        require(len(groups[prefix]) == n)
    for cat in ("knowledge_update", "instruction_following", "count", "preference"):
        groups[cat] = [r for r in groups["blind"] if r["cat"] == cat]
        require(len(groups[cat]) == (12 if cat in ("count", "preference") else 20))
    results = {k: compare(v) for k, v in groups.items()}
    for k, v in results.items():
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
                    x["p95_ms"],
                )
                for x in v["metrics"].values()
            ],
        )
    gates = (
        "full",
        "blind",
        "holdout",
        "fixture",
        "knowledge_update",
        "instruction_following",
        "count",
        "preference",
    )
    failures = {
        a: [k + "_" + f for k in gates for f in results[k]["metrics"][a]["violations"]]
        for a in old.ARMS[1:]
    }
    winner = results["full"]["winner"]
    return {
        "costs": costs,
        "groups": results,
        "failures": failures,
        "candidate": None if winner == "base" or failures[winner] else winner,
        "selected": "base",
        "promotion": False,
    }


def record(report):
    with journal() as db:
        for a, fail in report["failures"].items():
            history = db.history()
            (parent,) = [
                r
                for r in history
                if r.get("source") == "v031"
                and r["decision"] == "reject"
                and r["spec"]["action"] == a
            ]
            spec = {
                **parent["spec"],
                "code": load("freeze")["patch"],
                "inputs": digest(report["costs"]),
                "protocol": load("freeze")["protocol"],
                "evidence": digest(load("blind_lock")),
            }
            prior = [
                r for r in history if r["spec"] == spec and r["decision"] == "proposed"
            ]
            proposal = (
                prior[0] if prior else db.propose(spec, parent["id"], reason="code")
            )
            require(proposal["decision"] == "proposed")
            metrics = [report["groups"][k]["metrics"][a] for k in ("full", "blind")]
            status = (
                "reject"
                if fail
                else ("validate" if report["candidate"] == a else "hold")
            )
            key = db.record(
                spec,
                source="v032",
                source_hash=sha(OUT / "summary.json"),
                decision=status,
                failures=fail,
                losses=[i for x in metrics for i in x["lost"]],
                gains=[i for x in metrics for i in x["gained"]],
                budget={"calls": 684, "tokens": sum(x["tokens"] for x in metrics)},
                parent=proposal["id"],
            )
            print(a, status, key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    report = audit()
    store(OUT / "summary.json", report)
    print(report["costs"], report["failures"], report["candidate"])
    if args.record:
        record(report)
