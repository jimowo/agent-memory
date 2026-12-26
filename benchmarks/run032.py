"""Freeze and evaluate an allowlisted rewrite. Use --live only for authorized datasets."""

import argparse
import json
import sqlite3
from dataclasses import asdict
from pathlib import Path

from . import trials031 as old
from .experiment_store import digest, require
from .memory030 import sha
from .run031 import evaluate
from .scheduler031 import Budget, Scheduler, select
from .worktree032 import BASE, OUT, ROOT, WORK, diagnosis, sandbox


def store(path, value):
    body = value if isinstance(value, str) else json.dumps(value, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        require(path.read_text(encoding="utf8") == body)
    else:
        path.write_text(body, encoding="utf8", newline="\n")


def row(key, cat, q, stamp, h, order, depth, rubric, policy):
    ctx = policy(q, h, order, depth)
    base = old.contexts(q, h, order, depth)[old.BASE]
    require(ctx[old.BASE] == base and list(ctx[old.ADD])[:depth] == list(base))
    require(len(ctx[old.ADD]) <= len(base) + 1 and list(ctx[old.TRIM]) == list(base))
    for k, v in base.items():
        require(ctx[old.ADD][k] == v)
        if v[1].startswith("user:"):
            require(ctx[old.TRIM][k] == v)
    return {
        "id": key,
        "cat": cat,
        "q": q,
        "date": stamp,
        "contexts": ctx,
        "rubric": rubric,
        "risk": False,
    }


def development(policy):
    samples = []
    raw = json.loads(Path(".cache/lme_s.json").read_bytes())
    for i, (x, b) in enumerate(
        zip(raw, old.lines(Path(".cache/rc028/default.jsonl")), strict=True), 1
    ):
        require(x["question_id"] == b["id"])
        h = {
            f"D{s}:{j}": {"date": old.event_day(stamp, None), "text": text}
            for s, (session, stamp) in enumerate(
                zip(x["haystack_sessions"], x["haystack_dates"], strict=True)
            )
            for j, text in enumerate(old.chunks(session))
        }
        samples.append(
            row(
                f"lme:{i}",
                b["category"],
                x["question"],
                x["question_date"],
                h,
                b["ranking"],
                len(b["initial"]),
                x["answer"],
                policy,
            )
        )
    for key, cat, q, stamp, h, o, _, _, _, rubric in old.beam_data():
        samples.append(
            row("beam:" + key, cat, q, stamp, h, o, old.ars.depth(q), rubric, policy)
        )
    require(len(samples) == len({r["id"] for r in samples}) == 620)
    return samples


def previous():
    db = sqlite3.connect(
        (ROOT / ".cache/rc031/paired.sqlite").as_uri() + "?mode=ro", uri=True
    )
    try:
        return {
            k: json.loads(v)
            for k, v in db.execute("select job,data from attempts where state='done'")
        }
    finally:
        db.close()


class Replay:
    def __init__(self, engine, cache):
        self.engine = engine
        self.cache = cache

    def request(self, kind, payload, post, live):
        key = digest([kind, payload])
        if key in self.cache:
            return self.cache[key]
        return self.engine.request(kind, payload, post, live)


def prepare():
    original, _, _ = old.dataset()
    require(
        digest(original)
        == json.loads((ROOT / "benchmarks/results/v031/manifest.json").read_bytes())[
            "sample"
        ]
    )
    cache = previous()
    rep = Replay(None, cache)
    frozen = {
        r["id"]: r
        for r in json.loads((ROOT / "benchmarks/results/v031/paired.json").read_bytes())
    }
    for r in original:
        require(evaluate(rep, r, False) == frozen[r["id"]])
    issues = diagnosis(original)
    with sandbox(issues) as (policy, patch, locked, _):
        samples = development(policy)
        ids = {r["id"] for r in issues}
        for r in samples:
            r["risk"] = r["id"] in ids
        freeze = {
            "parent": BASE,
            "locked": locked,
            "patch": digest(patch),
            "protocol": sha(ROOT / "benchmarks/protocol032.md"),
            "sample": digest(samples),
            "issues": issues,
        }
        store(OUT / "candidate.patch", patch)
        store(OUT / "freeze.json", freeze)
    print("isolated rewrite verified, worktree removed", flush=True)
    return samples, freeze, cache


def schedule(name, samples, freeze, cache, live, workers):
    require(name in ("full", "blind") and workers > 0)
    locked = json.loads((OUT / "freeze.json").read_bytes())
    require(locked["protocol"] == sha(ROOT / "benchmarks/protocol032.md"))
    require(
        locked["patch"] == digest((OUT / "candidate.patch").read_text(encoding="utf8"))
    )
    require(freeze["sample"] == digest(samples))
    require((digest(freeze) if name == "full" else freeze["freeze"]) == digest(locked))
    require(len(samples) == (620 if name == "full" else 64))
    budget = (
        Budget(calls=2200, tokens=8000000, seconds=4200)
        if name == "full"
        else Budget(calls=280, tokens=1200000, seconds=1800)
    )
    manifest = {
        "name": name,
        "freeze": digest(freeze),
        "sample": digest(samples),
        "budget": asdict(budget),
    }
    engine = Scheduler(WORK / (name + ".sqlite"), manifest, budget)
    rep = Replay(engine, cache)
    groups = [[r for r in samples if r["risk"] == v] for v in (True, False)]

    def execute(r):
        return evaluate(rep, r, live)

    try:
        if name == "full":
            result = engine.execute(groups[:1], execute, workers=8)
            if result["status"] != "complete":
                print(result)
                return 1
            store(OUT / "counterexamples.json", result["rows"])
            print("counterexamples complete", flush=True)
        result = engine.execute(groups, execute, workers=workers)
        calls = [
            dict(r)
            for r in engine.db.execute(
                "select id,kind,state,charge,elapsed from attempts order by id"
            )
        ]
    finally:
        engine.close()
    if result["status"] != "complete":
        print(result)
        return 1
    require(not any(r["state"] in ("pending", "overrun") for r in calls))
    decision = select(result["rows"], old.ARMS, [r["id"] for r in samples])
    require(decision["status"] == "complete")
    store(
        OUT / (name + ".json"),
        {
            "manifest": manifest,
            "decision": decision,
            "paired": result["rows"],
            "calls": calls,
        },
    )
    print(name, len(calls), sum(c["charge"] for c in calls), decision["winner"])
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--workers", type=int, default=24)
    args = parser.parse_args()
    rows, lock, hits = prepare()
    raise SystemExit(schedule("full", rows, lock, hits, args.live, args.workers))
