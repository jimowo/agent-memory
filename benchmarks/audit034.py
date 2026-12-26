"""Offline v0.34 gates and optional private RSI journal entry."""

import argparse

from .experiment_store import journal
from .run034 import (
    ARMS,
    BASE,
    OUT,
    ROOT,
    digest,
    old,
    read,
    require,
    select,
    sha,
    store,
    wt,
)


def compare(rows):
    result = select(rows, ARMS, [r["id"] for r in rows])
    require(result["status"] == "complete")
    return result


def audit():
    prior = {r["id"]: r for r in read(wt.OUT / "full.json")["paired"]}
    groups = {}
    costs = {}
    locks = {}
    for name, n, c, t, s in (
        ("full", 620, 2200, 8000000, 4200),
        ("blind", 64, 280, 1200000, 1800),
    ):
        lock = locks[name] = read(OUT / (name + "_lock.json"))
        require(
            lock["parent"] == BASE
            and all(sha(ROOT / f) == h for f, h in lock["locked"].items())
        )
        require(lock["protocol"] == sha(ROOT / "benchmarks/protocol034.md"))
        require(
            lock["runner"] == sha(ROOT / "benchmarks/run034.py")
            and lock["adapter"] == sha(ROOT / "benchmarks/probes034.py")
        )
        require(
            lock["patch"]
            == digest((OUT / "candidate.patch").read_text(encoding="utf8"))
        )
        data = read(OUT / (name + ".json"))
        require(
            data["manifest"]
            == {
                "lock": digest(lock),
                "budget": {"calls": c, "tokens": t, "seconds": s, "attempts": 2},
            }
        )
        rows = groups[name] = data["paired"]
        require(len(rows) == n and compare(rows) == data["decision"])
        for r in rows:
            label = r["classification"]
            require(label in ("support", "exclude", "noise", "none"))
            require((label == "none") == (not r["prior"]["changed"]))
            require(
                r["role"] == r["prior" if label in ("support", "exclude") else "base"]
            )
            if name == "full":
                p = prior[r["id"]]
                require(r["prior"] == p[old.ADD] and r["base"] == p["base"])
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
            "tokens": tokens,
            "reader": sum(x["kind"] == "reader" for x in calls),
            "hash": digest(data),
        }
    require(
        all(locks["blind"][k] == v for k, v in locks["full"].items() if k != "sample")
    )
    prior_metrics = compare(groups["full"])["metrics"]["prior"]
    benefits, losses = prior_metrics["gained"], prior_metrics["lost"]
    require(len(benefits) == 3 and len(losses) == 4)
    groups["replay"] = [r for r in groups["full"] if r["risk"]]
    require(
        groups["replay"] == read(OUT / "replay.json") and len(groups["replay"]) == 7
    )
    require({r["id"] for r in groups["replay"]} == set(benefits + losses))
    for cat, n in (
        ("information_extraction", 20),
        ("contradiction_resolution", 20),
        ("positive", 8),
        ("negative", 8),
        ("unrelated", 8),
    ):
        groups[cat] = [r for r in groups["blind"] if r["cat"] == cat]
        require(len(groups[cat]) == n)
    groups["holdout"] = (
        groups["information_extraction"] + groups["contradiction_resolution"]
    )
    require(
        all(
            r["id"].startswith("holdout:") and r["id"].endswith("-0")
            for r in groups["holdout"]
        )
    )
    results = {k: compare(v) for k, v in groups.items()}
    failures = [
        k + "_" + f
        for k, v in results.items()
        for f in v["metrics"]["role"]["violations"]
    ]
    missed = [r["id"] for r in groups["replay"] if not r["role"]["score"]]
    if set(missed) & set(benefits):
        failures.append("lost_prior_gain")
    if set(missed) & set(losses):
        failures.append("unrecovered_loss")
    if results["full"]["winner"] != "role":
        failures.append("no_full_win")
    return {
        "missed": missed,
        "roles": {
            k: {
                label: sum(r["classification"] == label for r in rows)
                for label in ("none", "support", "exclude", "noise")
            }
            for k, rows in groups.items()
        },
        "costs": costs,
        "groups": results,
        "failures": failures,
        "selected": "base",
        "promotion": False,
    }


def record(report):
    with journal() as db:
        history = db.history()
        (p,) = [
            r
            for r in history
            if r.get("source") == "v033"
            and r["spec"]["action"] == old.ADD
            and r["decision"] == "reject"
        ]
        lock = read(OUT / "full_lock.json")
        spec = {
            **p["spec"],
            "code": lock["patch"],
            "inputs": lock["sample"],
            "protocol": lock["protocol"],
            "evidence": digest(lock["issues"]),
        }
        prev = [r for r in history if r["spec"] == spec and r["decision"] == "proposed"]
        proposal = prev[0] if prev else db.propose(spec, p["id"], reason="code")
        require(proposal["decision"] == "proposed")
        metrics = [report["groups"][k]["metrics"]["role"] for k in ("full", "blind")]
        key = db.record(
            spec,
            source="v034",
            source_hash=sha(OUT / "summary.json"),
            decision="reject" if report["failures"] else "validate",
            failures=report["failures"],
            losses=[i for x in metrics for i in x["lost"]],
            gains=[i for x in metrics for i in x["gained"]],
            budget={"calls": 684, "tokens": sum(x["tokens"] for x in metrics)},
            parent=proposal["id"],
        )
        print(key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    report = audit()
    store(OUT / "summary.json", report)
    for k, v in report["groups"].items():
        print(
            k,
            [
                (m["correct"], m["wrong"], m["refused"], m["changed"], m["tokens"])
                for m in v["metrics"].values()
            ],
        )
    print(report["costs"], report["failures"])
    if args.record:
        record(report)
