"""Paired uncached network timings on deterministic samples, outside scoring."""

import hashlib
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor

from memo_field.qa import Models, dense_search, live_post, visible

from .five100 import (
    LIVE,
    LOCAL,
    MODES,
    ROOT,
    Cached,
    Replay,
    closerouter,
    hp,
    ident,
    make_db,
    old,
    require,
    terms,
)


def sample(jobs):
    groups = []
    for name in sorted({x["name"] for x in jobs}):
        groups.append(
            sorted(
                [
                    x
                    for x in jobs
                    if x["name"] == name and ident(x) not in {"hotpot_584"}
                ],
                key=lambda x: hashlib.sha256(("v1.0.0:" + ident(x)).encode()).digest(),
            )[:20]
        )
    return [x for group in zip(*groups, strict=True) for x in group]


def prime(x, f):
    rows = visible(f, "9999-12-31", "")
    if f.db.execute("select count(*) from qa_vectors").fetchone()[0] == len(rows):
        return
    replay = Replay(x["q"]) if x["name"] == "lme" else None
    sf = Cached(
        os.getenv("MEMO_SILICONFLOW_KEY_FILE") if LIVE else None, 100, ROOT / "sf"
    )
    try:
        m = Models(replay.post if replay else sf.post, 100)
        dense_search(
            m,
            x["q"],
            {r["id"]: {"text": r["body"]} for r in rows},
            f,
            {r["id"]: r["id"] for r in rows},
            "9999-12-31",
            "",
        )
    finally:
        if replay:
            replay.vectors.close()


def direct(path, payload):
    for i in range(4):
        try:
            return live_post(path, payload)
        except (OSError, ValueError) as e:
            if i == 3 or (
                isinstance(e, ValueError)
                and not str(e).endswith(("429", "500", "502", "503", "504"))
            ):
                raise
            time.sleep(2**i)


def measure(x):
    uid = ident(x)
    modes = list(MODES)
    random.Random(uid).shuffle(modes)
    for mode in modes:
        dest = ROOT / "online" / (uid + "_" + mode + ".json")
        if dest.exists():
            continue
        require(LIVE)
        f = make_db(x)
        prime(x, f)
        f.model_post = direct
        q = x["q"]
        start = time.perf_counter()
        if mode in MODES[:2]:
            words = terms(q, True)
            hits = f.recall(
                q if len(words) <= 64 else " ".join(words[:64]), mode=mode, limit=10
            )["hits"]
            memory = [[LOCAL.dates[h["source"]], h["body"]] for h in hits]
            user = json.dumps({"question": q, "memory": memory}, ensure_ascii=False)
            for cap in (900, 3000, 8192):
                data = {
                    "model": hp.MODEL,
                    "temperature": 0,
                    "max_tokens": cap,
                    "messages": [
                        {"role": "system", "content": old.READ},
                        {"role": "user", "content": user},
                    ],
                }
                res = direct(closerouter.PATH, data)
                if (res["choices"][0]["message"].get("content") or "").strip():
                    break
        else:
            opts = (
                {"recover": True, "facts": "selective", "events": "guarded"}
                if mode == "enhanced"
                else {}
            )
            f.ask(q, question_date=x["stamp"], debug=True, **opts)
        hp.save(dest, {"ms": round(1000 * (time.perf_counter() - start), 3)})


if __name__ == "__main__":
    jobs = sample(hp.load(ROOT / "jobs.json"))
    require(len(jobs) == 100)
    with ThreadPoolExecutor(6) as pool:
        tasks = [pool.submit(measure, x) for x in jobs]
        for x, t in zip(jobs, tasks, strict=True):
            if t.exception():
                print(ident(x), str(t.exception())[:120], flush=True)
        require(all(not t.exception() for t in tasks))
