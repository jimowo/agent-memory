"""Paired five-suite evaluation with private resumable model caches."""

import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from memo_field import Field, __version__, closerouter, terms
from memo_field.cached_sf import Cached
from memo_field.qa import RANK_PATH, usage_tokens

from . import e2e100 as old
from .blind023 import STAMP
from .lme_core import CACHE, Replay, chunks, event_day
from .stable100 import conversations, hp, require

ROOT = Path(".cache/five100")
MODES = ("classic", "graph", "default", "enhanced")
LIVE = "--live" in sys.argv
LOCAL = threading.local()


def setup():
    groups = {}
    refs = dict(old.references())
    for name, num, docs, queries in conversations():
        group = name + num
        groups[group] = docs
        for i, (cat, q, gold) in enumerate(queries):
            key = f"{num}:{i}"
            question, answer = refs[name, key]
            require(question == q)
            valid = bool(gold and gold <= {d[0] for d in docs})
            yield (
                name,
                key,
                group,
                q,
                cat,
                sorted(gold) if valid else [],
                answer,
                max(d[2] for d in docs),
                cat == "abstention",
                docs,
            )
    for i, (x, (_, q, docs)) in enumerate(
        zip(hp.dataset()[0], hp.jobs(), strict=True), 100
    ):
        titles = x["context"]["title"]
        gold = sorted({str(titles.index(t)) for t in x["supporting_facts"]["title"]})
        yield (
            "hotpot",
            str(i),
            "hp" + str(i),
            q,
            x["type"],
            gold,
            x["answer"],
            STAMP,
            False,
            [(str(j), str(j), STAMP, t) for j, t in enumerate(docs)],
        )
    for x in json.loads((CACHE / "lme_s.json").read_bytes()):
        key = x["question_id"]
        ab = key.endswith("_abs")
        gold = (
            []
            if ab
            else [
                str(x["haystack_session_ids"].index(t)) for t in x["answer_session_ids"]
            ]
        )
        docs = [
            (str(n), str(n), event_day(day, None), body)
            for n, (session, day) in enumerate(
                zip(x["haystack_sessions"], x["haystack_dates"], strict=True)
            )
            for body in chunks(session)
        ]
        yield (
            "lme",
            key,
            "lme" + key,
            x["question"],
            x["question_type"],
            gold,
            x["answer"],
            x["question_date"],
            ab,
            docs,
        )


def prepare():
    jobs = []
    for name, key, group, q, cat, gold, answer, stamp, ab, docs in setup():
        path = ROOT / "docs" / (group + ".json")
        if not path.exists():
            hp.save(path, docs)
        jobs.append(
            {
                "name": name,
                "id": key,
                "group": group,
                "q": q,
                "cat": cat,
                "gold": gold,
                "answer": answer,
                "stamp": stamp,
                "absent": ab,
            }
        )
    require(len(jobs) == 2980)
    hp.save(ROOT / "jobs.json", jobs)


def ident(x):
    return x["name"] + "_" + x["id"].replace(":", "_")


SNAPSHOTS = {}
LOCK = threading.Lock()


def make_db(x):
    group = x["group"]
    if getattr(LOCAL, "group", None) == group:
        return LOCAL.field
    if x["name"] in ("lme", "hotpot"):
        return build_db(x)
    with LOCK:
        if group not in SNAPSHOTS:
            f = build_db(x)
            SNAPSHOTS[group] = (f.db.serialize(), LOCAL.dates)
            return f
    if hasattr(LOCAL, "field"):
        LOCAL.field.db.close()
    db, LOCAL.dates = SNAPSHOTS[group]
    f = Field(":memory:", "eval", "trial")
    f.db.deserialize(db)
    LOCAL.field = f
    LOCAL.group = group
    return f


def build_db(x):
    group = x["group"]
    if getattr(LOCAL, "group", None) == group:
        return LOCAL.field
    if hasattr(LOCAL, "field"):
        LOCAL.field.db.close()
    f = Field(":memory:", "eval", "trial")
    LOCAL.dates = {}
    for i, (src, sess, day, body) in enumerate(
        hp.load(ROOT / "docs" / (group + ".json"))
    ):
        LOCAL.dates[src] = day
        for off in range(0, len(body), 15000):
            text = body[off : off + 15000].strip()
            if text:
                f.remember(
                    text,
                    source=src,
                    session=sess,
                    key=f"turnid{i + 1}x{off}" if off else f"turnid{i + 1}",
                    reference_date=day,
                )
    LOCAL.field = f
    LOCAL.group = group
    return f


def invoke(x, mode, f):
    q = x["q"]
    replay = Replay(q) if x["name"] == "lme" and mode in MODES[2:] else None
    sf = Cached(
        os.getenv("MEMO_SILICONFLOW_KEY_FILE") if LIVE else None, 200, ROOT / "sf"
    )
    chat = closerouter.Chat(True if LIVE else None, 100, ROOT)
    calls = []
    ranked = []

    def post(path, data):
        if replay:
            res = replay.post(path, data)
        elif path == closerouter.PATH:
            marker = (
                ROOT
                / "errors"
                / (
                    hashlib.sha256(
                        json.dumps(data, sort_keys=True).encode()
                    ).hexdigest()
                    + ".json"
                )
            )
            if marker.exists():
                raise ValueError(hp.load(marker)["error"])
            try:
                res = chat.post(path, data)
            except ValueError as exc:
                if LIVE and str(exc) == "CloseRouter HTTP 400":
                    hp.save(marker, {"error": str(exc)})
                raise
        else:
            res = sf.post(path, data)
        if path == RANK_PATH:
            ranked.extend(
                data["documents"][r["index"]]
                for r in sorted(res["results"], key=lambda a: -a["relevance_score"])[
                    :10
                ]
            )
        calls.append([path, usage_tokens(res)])
        return res

    f.model_post = post
    start = time.perf_counter()
    try:
        if mode in MODES[:2]:
            words = terms(q, True)
            hits = f.recall(
                q if len(words) <= 64 else " ".join(words[:64]), mode=mode, limit=10
            )["hits"]
            sources = [h["source"] for h in hits]
            memory = [[LOCAL.dates[h["source"]], h["body"]] for h in hits]
            user = json.dumps({"question": q, "memory": memory}, ensure_ascii=False)
            for cap in (900, 3000, 8192):
                marker = (
                    ROOT
                    / "errors"
                    / (
                        hashlib.sha256(
                            (old.READ + user + str(cap)).encode()
                        ).hexdigest()
                        + ".json"
                    )
                )
                try:
                    if marker.exists():
                        raise ValueError(hp.load(marker)["error"])
                    r = hp.call("stable100_read", old.READ, user, LIVE, cap=cap)
                except ValueError as exc:
                    if str(exc) != "CloseRouter HTTP 400":
                        raise
                    if LIVE and not marker.exists():
                        hp.save(marker, {"error": str(exc)})
                    return {
                        "error": str(exc),
                        "answer": "",
                        "sources": sources,
                        "ms": round((time.perf_counter() - start) * 1000, 3),
                        "calls": calls,
                    }
                calls.append([closerouter.PATH, r["usage"].get("total_tokens")])
                answer = r["answer"]
                if answer:
                    break
        else:
            settings = (
                {"recover": True, "facts": "selective", "events": "guarded"}
                if mode == "enhanced"
                else {}
            )
            result = f.ask(q, question_date=x["stamp"], debug=True, **settings)
            answer = result["answer"]
            trace = result["trace"]
            byid = {
                r["id"]: r["source"] for r in f.rows("SELECT id,source FROM memories")
            }
            sources = [byid[trace["ids"][k]] for k in trace["ranking"][:10]]
        elapsed = time.perf_counter() - start
        return {
            "answer": answer,
            "sources": sources,
            "ms": round(elapsed * 1000, 3),
            "calls": calls,
        }
    except ValueError as exc:
        if str(exc) != "CloseRouter HTTP 400" or not ranked:
            raise
        docs = f.rows("SELECT body,source FROM memories")
        sources = []
        for body in ranked:
            ids = {d["source"] for d in docs if d["body"][:1600] == body}
            require(len(ids) == 1)
            sources.append(ids.pop())
        return {
            "error": str(exc),
            "answer": "",
            "sources": sources,
            "ms": round((time.perf_counter() - start) * 1000, 3),
            "calls": calls,
        }
    finally:
        if replay:
            replay.vectors.close()


def run_one(x):
    for mode in MODES:
        dest = ROOT / "results" / (ident(x) + "_" + mode + ".json")
        if dest.exists():
            continue
        f = make_db(x)
        out = invoke(x, mode, f)
        hp.save(dest, out)


def main():
    require(__version__ == "1.0.0")
    print(__version__, Field.__module__, flush=True)
    ROOT.mkdir(exist_ok=True)
    if "--prepare" in sys.argv:
        prepare()
        return
    jobs = hp.load(ROOT / "jobs.json")
    if "--sets" in sys.argv:
        jobs = [
            x
            for x in jobs
            if x["name"] in sys.argv[sys.argv.index("--sets") + 1].split(",")
        ]
    if "--groups" in sys.argv:
        groups = sys.argv[sys.argv.index("--groups") + 1].split(",")
        jobs = [x for x in jobs if x["group"] in groups]
    if "--limit" in sys.argv:
        jobs = jobs[: int(sys.argv[sys.argv.index("--limit") + 1])]
    workers = (
        int(sys.argv[sys.argv.index("--workers") + 1])
        if "--workers" in sys.argv
        else 16
    )
    with ThreadPoolExecutor(workers) as pool:
        todo = {pool.submit(run_one, x): x for x in jobs}
        failed = 0
        for i, task in enumerate(as_completed(todo), 1):
            if task.exception():
                failed += 1
                print(
                    ident(todo[task]),
                    type(task.exception()).__name__,
                    str(task.exception())[:120],
                    flush=True,
                )
            if i % 25 == 0:
                print(i, failed, flush=True)
        require(failed == 0)


if __name__ == "__main__":
    main()
