"""Replay v0.34, synthesize conflict retrieval and run frozen paired trials."""

import argparse
import difflib
import inspect
import json
import tempfile
import textwrap
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from . import worktree032 as wt
from .conflict035 import reconcile
from .probes035 import probes
from .review035 import cached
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
OUT = wt.OUT.with_name("v035")
WORK = wt.WORK.with_name("rc035")
BASE = "1dba4d529293d2125bd32d2f689c9d429a0e7d63"
ARMS = ("base", "local", "both")


def read(path):
    return json.loads(path.read_bytes())


def parent():
    require(wt.git(ROOT, "rev-parse", "v0.34.0-rc.1^{}").strip() == BASE)
    paths = [
        *wt.LOCKED,
        "benchmarks/results/v034/full.json",
        "benchmarks/results/v034/blind.json",
        "benchmarks/run034.py",
        "benchmarks/results/v033/full.json",
        "benchmarks/run033.py",
        "benchmarks/event033.py",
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


@contextmanager
def isolated():
    locked = parent()
    source = wt.git(ROOT, "show", BASE + ":" + wt.TARGET)
    template = textwrap.indent(inspect.getsource(reconcile), "    ")
    target = source.replace(
        "    refs = order[:depth]", template + "\n    refs = order[:depth]", 1
    )
    target = (
        target[: target.index("    add = base.copy()")]
        + """    return {BASE:base,ADD:reconcile(q,h,refs,True),TRIM:reconcile(q,h,refs,False)}


"""
        + target[target.index("def dataset()") :]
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
            yield policy, patch, locked, tree
            verify()
        finally:
            wt.git(ROOT, "worktree", "remove", "--force", str(tree))
            require(not tree.exists() and parent() == locked)


LIMITS = {
    "replay": (20, 120, 600000, 1200),
    "full": (620, 2200, 8000000, 4200),
    "blind": (40, 280, 1200000, 1800),
}


def build(name):
    pending = []
    with isolated() as (policy, patch, locked, _):

        def adapter(q, h, o, d):
            x = policy(q, h, o, d)
            base = x[old.BASE]
            require(base == old.contexts(q, h, o, d)[old.BASE])
            for arm, extra in ((old.ADD, 2), (old.TRIM, 0)):
                ids = [k.split(" ")[0] for k in x[arm]]
                require(
                    len(ids) == len(set(ids)) <= len(base) + extra
                    and set(base) <= set(ids)
                )
                for k, v in zip(ids, x[arm].values(), strict=True):
                    require(v == [h[k]["date"], h[k]["text"][:1200]])
            pending.append(x)
            return dict.fromkeys(old.ARMS, base)

        lock = {
            "parent": BASE,
            "locked": locked,
            "patch": digest(patch),
            "review": sha(OUT / "review.json"),
            "code": {
                f: sha(ROOT / "benchmarks" / f)
                for f in (
                    "protocol035.md",
                    "run035.py",
                    "review035.py",
                    "probes035.py",
                    "conflict035.py",
                )
            },
        }
        store(OUT / "candidate.patch", patch)
        store(OUT / "freeze.json", lock)
        rows = (
            development(adapter)
            if name == "full"
            else list(probes(adapter, int(name == "blind")))
        )
        for r, x in zip(rows, pending, strict=True):
            r["contexts"] = x
        require(len(rows) == len({r["id"] for r in rows}) == LIMITS[name][0])
    return rows, lock


def run(name, live):
    rows, lock = build(name)
    _, c, t, s = LIMITS[name]
    budget = Budget(calls=c, tokens=t, seconds=s)
    manifest = {
        "freeze": digest(lock),
        "sample": digest(rows),
        "budget": asdict(budget),
    }
    cache = {}
    if name == "full":
        cache = previous()
        cache.update(cached(wt.WORK / "full.sqlite"))
    elif name == "replay":
        cache = cached(WORK.parent / "rc034/blind.sqlite")
    if cache:
        before = {
            r["id"]: r["base"]
            for r in read(
                OUT.parent / "v034" / ("full.json" if name == "full" else "blind.json")
            )["paired"]
        }
        for r in rows:
            base = dict.fromkeys(old.ARMS, r["contexts"]["base"])
            require(
                evaluate(Replay(None, cache), {**r, "contexts": base}, False)["base"]
                == before[r["id"]]
            )
    engine = Scheduler(WORK / (name + ".sqlite"), manifest, budget)

    def score(r):
        x = evaluate(Replay(engine, cache), r, live)
        x["local"] = x.pop(old.TRIM)
        x["both"] = x.pop(old.ADD)
        x["extra"] = len(r["contexts"][old.ADD]) - len(r["contexts"]["base"])
        return x

    try:
        result = engine.execute([rows], score, workers=12)
        if result["status"] != "complete":
            print(name, result["status"], "fallback base")
            return False
        calls = [
            dict(x)
            for x in engine.db.execute(
                "select id,kind,state,charge,elapsed from attempts order by id"
            )
        ]
        require(all(x["state"] == "done" for x in calls))
    finally:
        engine.close()
    decision = select(result["rows"], ARMS, [r["id"] for r in rows])
    require(decision["status"] == "complete")
    store(
        OUT / (name + ".json"),
        {
            "manifest": manifest,
            "paired": result["rows"],
            "calls": calls,
            "decision": decision,
        },
    )
    print(
        name,
        len(calls),
        sum(x["charge"] for x in calls),
        [
            (m["changed"], m["correct"], m["refused"])
            for m in decision["metrics"].values()
        ],
        flush=True,
    )
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    for stage in LIMITS:
        if not run(stage, args.live):
            raise SystemExit(1)
