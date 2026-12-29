"""Paired regression with isolated candidate caches, no reference in reader."""

import sys
import time

from memo_field.consistency import BASE
from memo_field.memo_siliconflow import usage_tokens

from .dual101 import ROOT, SECOND, batch, frozen, grade, original
from .paired_five100 import PAIR, b, prime, restore
from .time_five100 import direct, sample


def run(x, level):
    uid = b.ident(x)
    out = ROOT / str(level) / (uid + ".json")
    if out.exists():
        return
    f = b.make_db(x)
    seed = PAIR / "seeds" / out.name
    if seed.exists():
        restore(b.hp.load(seed), f)
    else:
        f.db.execute("DELETE FROM qa_vectors")
        prime(x, f)
    ask = f.ask
    chat = b.closerouter.Chat(True if b.LIVE else None, 8, ROOT)
    extra = []
    meta = {}

    def wrapper(*args, **kwargs):
        post = f.model_post

        def dispatch(path, data):
            if path == b.closerouter.PATH and data["messages"][0]["content"].startswith(
                BASE
            ):
                result = chat.post(path, data)
                extra.append([path, usage_tokens(result)])
                return result
            return post(path, data)

        f.model_post = dispatch
        result = ask(*args, **kwargs, audit=level)
        meta["audit"] = result["trace"]["ars"].get("audit", "skip")
        return result

    f.ask = wrapper
    try:
        v = b.invoke(x, "default", f)
    finally:
        f.ask = ask
    old = original(x, "default")
    if v["sources"] != old["sources"] or v["calls"] != old["calls"]:
        raise ValueError("baseline mismatch")
    v["calls"].extend(extra)
    v.update(meta)
    b.hp.save(out, v)


def score(x, levels):
    uid = b.ident(x)
    out = ROOT / ("grade" + "".join(map(str, levels))) / (uid + ".json")
    if out.exists():
        return
    old = original(x, "default")["answer"].strip()
    texts = [b.hp.load(ROOT / str(k) / out.name)["answer"].strip() for k in levels]
    changes = list(dict.fromkeys(t for t in texts if t != old))
    grades = {}
    for m in (b.closerouter.JUDGE, SECOND):
        values = grade(x, changes, m) if changes else []
        lookup = dict(zip(changes, values, strict=True))
        grades[m] = [lookup.get(t) for t in texts]
    b.hp.save(out, grades)


def timing(x):
    out = ROOT / "online" / (b.ident(x) + ".json")
    if out.exists():
        return
    if not b.LIVE:
        raise ValueError("requires --live")
    f = b.make_db(x)
    prime(x, f)
    f.model_post = direct
    start = time.perf_counter()
    f.ask(x["q"], question_date=x["stamp"], debug=True, audit=3)
    b.hp.save(out, {"ms": 1000 * (time.perf_counter() - start)})


if __name__ == "__main__":
    rows = frozen()
    jobs = b.hp.load(b.ROOT / "jobs.json")
    if "--timing" in sys.argv:
        batch(timing, sample(jobs), 4)
    else:
        levels = [3]
        if "--flips" in sys.argv:
            levels = [1, 2, 3]
            jobs = [
                x
                for x in jobs
                if x["name"] == "beam"
                and (r := rows[b.ident(x)])["default"]["correct"]
                != r["graph"]["correct"]
            ]

        def task(x):
            for k in levels:
                run(x, k)
            score(x, levels)
            if len(levels) > 1:
                for level in levels:
                    score(x, [level])

        batch(task, jobs, 6)
