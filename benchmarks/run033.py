"""Replay v0.32, synthesize a constrained event gate and run frozen paired trials."""

import argparse
import difflib
import inspect
import json
import secrets
import sqlite3
import tempfile
import textwrap
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from . import worktree032 as wt
from .event033 import event_match
from .probes033 import fixtures, probes
from .run032 import (
    Budget,
    Replay,
    Scheduler,
    development,
    digest,
    evaluate,
    old,
    previous,
    require,
    select,
    sha,
    store,
)

ROOT = wt.ROOT
OUT = wt.OUT.with_name("v033")
WORK = wt.WORK.with_name("rc033")
BASE = "e07bd21b65e5ab301d5708c6834ddfbf20bb480a"
ARMS = ("base", "prior", "event")


def read(path):
    return json.loads(path.read_bytes())


def parent():
    require(wt.git(ROOT, "rev-parse", "v0.32.0-rc.1^{}").strip() == BASE)
    paths = [
        *wt.LOCKED,
        "benchmarks/worktree032.py",
        "benchmarks/run032.py",
        "benchmarks/results/v032/freeze.json",
        "benchmarks/results/v032/full.json",
        "benchmarks/results/v032/candidate.patch",
    ]
    for f in paths:
        require(
            (ROOT / f).read_text(encoding="utf8")
            == wt.git(ROOT, "show", BASE + ":" + f)
        )
    return {f: sha(ROOT / f) for f in paths}


def review(policy):
    prior = read(wt.OUT / "full.json")
    lost = set(prior["decision"]["metrics"][old.ADD]["lost"])
    issues = []
    for key, cat, q, _, h, order, *_ in old.beam_data():
        if "beam:" + key not in lost:
            continue
        data = policy(q, h, order, old.ars.depth(q))
        (k,) = data[old.ADD].keys() - data[old.BASE].keys()
        text = data[old.ADD][k][1]
        seen = " ".join(v[1] for v in data[old.BASE].values())
        issues.append(
            {
                "id": "beam:" + key,
                "category": cat,
                "addition": digest(text),
                "shared": len(old.terms(q) & old.terms(text)),
                "consistent": event_match(q, seen, text),
            }
        )
    require(len(issues) == len(lost) == 4)
    return issues


@contextmanager
def isolated():
    locked = parent()
    raw = wt.git(ROOT, "show", BASE + ":" + wt.TARGET)
    source = wt.rewrite(raw, read(wt.OUT / "freeze.json")["issues"])
    prior = wt.function(source)
    issues = review(prior)
    require(any(not r["consistent"] for r in issues))
    template = textwrap.indent(inspect.getsource(event_match), "    ")
    target = source.replace(
        "    refs = order[:depth]", template + "\n    refs = order[:depth]", 1
    ).replace(
        "            add[k] = record(k)",
        "            if event_match(q, seen, record(k)[1]):\n                add[k] = record(k)",
        1,
    )
    patch = "".join(
        difflib.unified_diff(
            source.splitlines(True),
            target.splitlines(True),
            "a/" + wt.TARGET,
            "b/" + wt.TARGET,
        )
    )
    WORK.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        tree = Path(tmp) / "checkout"
        wt.git(ROOT, "worktree", "add", "--detach", str(tree), BASE)
        try:
            file = tree / wt.TARGET
            file.write_text(target, encoding="utf8", newline="\n")

            def verify():
                require(wt.git(tree, "rev-parse", "HEAD").strip() == BASE)
                require(
                    wt.git(tree, "diff", "HEAD", "--name-only").splitlines()
                    == [wt.TARGET]
                )
                require(
                    not wt.git(
                        tree, "ls-files", "--others", "--exclude-standard"
                    ).strip()
                )
                require(file.read_text(encoding="utf8") == target)

            verify()
            policy = wt.function(target)
            yield prior, policy, patch, issues, locked, tree
            verify()
        finally:
            wt.git(ROOT, "worktree", "remove", "--force", str(tree))
            require(not tree.exists() and parent() == locked)


def build(blind):
    with isolated() as (prior, policy, patch, issues, locked, _):

        def paired(q, h, o, d):
            p = prior(q, h, o, d)
            x = policy(q, h, o, d)
            require(
                x[old.BASE] == p[old.BASE] and x[old.ADD] in (p[old.ADD], p[old.BASE])
            )
            # Keep the frozen reader's three slots. Rename internal slots after scoring.
            x[old.TRIM] = p[old.ADD]
            return x

        # row() checks compression invariants, so stage the prior outside that validation.
        def adapter(q, h, o, d):
            x = paired(q, h, o, d)
            original.append(x[old.TRIM])
            x[old.TRIM] = x[old.BASE]
            return x

        original = []
        lock = {
            "parent": BASE,
            "locked": locked,
            "issues": issues,
            "patch": digest(patch),
            "protocol": sha(ROOT / "benchmarks/protocol033.md"),
            "adapter": sha(ROOT / "benchmarks/probes033.py"),
            "runner": sha(Path(__file__)),
        }
        if blind:
            freeze = read(OUT / "full_lock.json")
            require(all(freeze[k] == v for k, v in lock.items()))
            path = OUT / "blind_lock.json"
            seed = read(path)["seed"] if path.exists() else secrets.randbits(48)
            lock["seed"] = seed
            rows = [*probes(adapter), *fixtures(adapter, seed)]
        else:
            rows = development(adapter)
        for r, p in zip(rows, original, strict=True):
            r["contexts"][old.TRIM] = p
            r["risk"] = r["id"] in {x["id"] for x in issues}
        require(len(rows) == len({r["id"] for r in rows}) == (64 if blind else 620))
        lock["sample"] = digest(rows)
    store(OUT / "candidate.patch", patch)
    store(OUT / ("blind_lock.json" if blind else "full_lock.json"), lock)
    return rows, lock


def run(blind, live):
    rows, lock = build(blind)
    name = "blind" if blind else "full"
    cache = {}
    frozen = {}
    if not blind:
        cache = previous()
        db = sqlite3.connect((wt.WORK / "full.sqlite").as_uri() + "?mode=ro", uri=True)
        try:
            cache.update(
                {
                    k: json.loads(v)
                    for k, v in db.execute(
                        "select job,data from attempts where state='done'"
                    )
                }
            )
        finally:
            db.close()
        frozen = {r["id"]: r for r in read(wt.OUT / "full.json")["paired"]}
    budget = (
        Budget(calls=280, tokens=1200000, seconds=1800)
        if blind
        else Budget(calls=2200, tokens=8000000, seconds=4200)
    )
    manifest = {"lock": digest(lock), "budget": asdict(budget)}
    engine = Scheduler(WORK / (name + ".sqlite"), manifest, budget)

    def score(r):
        result = evaluate(Replay(engine, cache), r, live)
        result["prior"] = result.pop(old.TRIM)
        result["event"] = result.pop(old.ADD)
        if frozen:
            before = frozen[r["id"]]
            require(
                result["base"] == before["base"] and result["prior"] == before[old.ADD]
            )
        return result

    try:
        groups = [[r for r in rows if r["risk"] == v] for v in (True, False)]
        if not blind:
            replay = engine.execute(groups[:1], score, workers=4)
            require(replay["status"] == "complete")
            store(OUT / "replay.json", replay["rows"])
        res = engine.execute(groups, score, workers=12)
        if res["status"] != "complete":
            print(res["status"], "fallback base")
            return 1
        calls = [
            dict(x)
            for x in engine.db.execute(
                "select id,kind,state,charge,elapsed from attempts order by id"
            )
        ]
        require(all(x["state"] == "done" for x in calls))
    finally:
        engine.close()
    decision = select(res["rows"], ARMS, [r["id"] for r in rows])
    require(decision["status"] == "complete")
    store(
        OUT / (name + ".json"),
        {
            "manifest": manifest,
            "paired": res["rows"],
            "calls": calls,
            "decision": decision,
        },
    )
    print(name, len(calls), sum(x["charge"] for x in calls), decision["metrics"])
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--blind", action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    raise SystemExit(run(args.blind, args.live))
