"""Resolve cold/warm vector batch differences before paired scoring."""

import sys
import time

from memo_field.qa import EMBED_PATH

from . import five100 as b
from .judge_five100 import evaluate
from .time_five100 import prime

PAIR = b.ROOT / "paired"


def restore(z, f):
    if not hasattr(b.LOCAL, "prime_group") or b.LOCAL.prime_group != z["group"]:
        b.LOCAL.prime_group = z["group"]
        b.LOCAL.batches = {}
    uid = b.ident(z)
    f.db.execute("delete from qa_vectors")
    if uid in b.LOCAL.batches:
        f.db.executemany(
            "INSERT INTO qa_vectors(mid,model,dimensions,prefix_length,vector) VALUES(?,?,?,?,?)",
            b.LOCAL.batches[uid],
        )
        f.db.commit()
    else:
        prime(z, f)
        b.LOCAL.batches[uid] = f.db.execute(
            "SELECT mid,model,dimensions,prefix_length,vector FROM qa_vectors"
        ).fetchall()


def seed_for(x):
    path = b.ROOT / "results" / (b.ident(x) + "_default.json")
    if not path.exists():
        return False
    return sum(k == EMBED_PATH for k, v in b.hp.load(path)["calls"]) > 1


def paired(x, first, measure=False):
    uid = b.ident(x)
    dest = PAIR / "grades" / (uid + ".json")
    if dest.exists() and not measure:
        return
    f = b.make_db(x)
    seeds = first[x["group"]]
    restart = PAIR / "reindexed" / (uid + ".json")
    if (
        len(seeds) == 1
        or seed_for(x)
        or restart.exists()
        or "--reindex-pending" in sys.argv
    ):
        if "--reindex-pending" in sys.argv and not measure:
            b.hp.save(restart, {"reason": "rebuild interrupted vector batch"})
        f.db.execute("delete from qa_vectors")
        prime(x, f)
    else:
        saved = b.hp.load(b.ROOT / "results" / (uid + "_enhanced.json"))
        seedfile = PAIR / "seeds" / (uid + ".json")
        choices = (
            [b.hp.load(seedfile)]
            if seedfile.exists()
            else sorted(seeds, key=lambda z: not seed_for(z))
        )
        live = b.LIVE
        try:
            b.LIVE = False
            for z in choices:
                try:
                    # A stopped worker can leave a cached document batch without a result.
                    restore(z, f)
                    result = b.invoke(x, "enhanced", f)
                except ValueError as exc:
                    if "Cache miss" in str(exc):
                        continue
                    raise
                if (
                    result["sources"] == saved["sources"]
                    and result["answer"] == saved["answer"]
                ):
                    if not seedfile.exists():
                        b.hp.save(seedfile, z)
                    break
            else:
                raise ValueError("missing vector batch")
        finally:
            b.LIVE = live
    same = True
    readings = {}
    for mode in b.MODES:
        file = uid + "_" + mode + ".json"
        path = PAIR / "results" / file
        if measure:
            value = b.invoke(x, mode, f)
            saved = b.hp.load(path)
            b.require(all(value[k] == saved[k] for k in ("answer", "sources", "calls")))
            readings[mode] = value["ms"]
            continue
        original = b.hp.load(b.ROOT / "results" / file)
        if not path.exists():
            value = original if mode in b.MODES[:2] else b.invoke(x, mode, f)
            b.hp.save(path, value)
        same &= b.hp.load(path)["answer"] == original["answer"]
    if measure:
        b.hp.save(PAIR / "local" / (uid + ".json"), readings)
        return
    a, c = [
        b.hp.load(PAIR / "results" / (uid + "_" + mode + ".json"))
        for mode in b.MODES[2:]
    ]
    b.require(a["sources"] == c["sources"])
    if same and (b.ROOT / "grades" / dest.name).exists():
        b.hp.save(dest, b.hp.load(b.ROOT / "grades" / dest.name))
    else:
        b.require(evaluate(x, PAIR))


def main():
    jobs = b.hp.load(b.ROOT / "jobs.json")
    first = {}
    for x in jobs:
        first.setdefault(x["group"], []).append(x)
    measure = "--time" in sys.argv
    b.require(not (measure and b.LIVE))
    if "--groups" in sys.argv:
        jobs = [
            x
            for x in jobs
            if x["group"] in sys.argv[sys.argv.index("--groups") + 1].split(",")
        ]
    if "--set" in sys.argv:
        jobs = [x for x in jobs if x["name"] == sys.argv[sys.argv.index("--set") + 1]]
    if "--limit" in sys.argv:
        jobs = jobs[: int(sys.argv[sys.argv.index("--limit") + 1])]
    while True:
        todo = []
        for x in jobs:
            uid = b.ident(x)
            if measure and (PAIR / "local" / (uid + ".json")).exists():
                continue
            if measure and not (PAIR / "grades" / (uid + ".json")).exists():
                todo.append(x)
                continue
            if not measure and not (b.ROOT / "grades" / (uid + ".json")).exists():
                todo.append(x)
                continue
            try:
                paired(x, first, measure)
            except (ValueError, OSError, KeyError, RuntimeError) as e:
                print(uid, type(e).__name__, str(e)[:100], flush=True)
                todo.append(x)
        print("remaining", len(todo), flush=True)
        if not todo or "--watch" not in sys.argv:
            break
        jobs = todo
        time.sleep(35)
    b.require(not todo)


if __name__ == "__main__":
    main()
