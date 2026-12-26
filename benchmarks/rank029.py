"""Offline unless LIVE029=1. Shadow never changes a reader request."""

import ast
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, date, datetime
from pathlib import Path

from memo_field import ars, liteftp
from memo_field.adaptive import Observation, RankPolicy
from memo_field.cached_sf import Cached
from memo_field.qa import Models, read_ranked
from memo_field.tracking import Tracker

from .ablate028 import Intervention
from .lme_core import chunks, run
from .trace027 import validate

WORK = Path(".cache/rc029")
OUT = Path("benchmarks/results/v029")
BEAM = Path("benchmarks/results/v014/beam")


def lines(p):
    return [json.loads(l) for l in p.read_text(encoding="utf8").splitlines()]


def save(p, r):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(r), encoding="utf8")
    tmp.replace(p)


def policy(i=0):
    labels = {
        "multi-session": "multi",
        "temporal-reasoning": "time",
        "single-session-preference": "preference",
    }
    day = date(2026, 12, 26)
    return RankPolicy(
        tuple(
            Observation(
                labels[r["category"]], day, r["base"]["score"] - r["read"]["score"]
            )
            for r in lines(Path("benchmarks/results/v028/paired.jsonl"))
            if i != r["index"]
        ),
        day,
        warmup_days=0,
    )


class Trial(Intervention):
    def wrap(self, post):
        return super().wrap(post, work=WORK, opt_in="LIVE029")


def trial():
    return Trial("base", [])


def lme(item):
    mode, i, x, b = item
    file = WORK / f"{mode}-{i}.json"
    if file.exists() and os.getenv("VERIFY029") != "1":
        return
    active = mode == "active"
    r = run(x, trial(), policy=policy(i), apply=active)
    if "error" in r:
        raise ValueError((i, r["error"], r["phase"]))
    if not active and (
        validate(b, r)["diff"] or b["tracking"]["stages"] != r["tracking"]["stages"]
    ):
        raise ValueError(("shadow drift", i))
    plan = r["ranking_trial"]
    if plan["original"] != b["tracking"]["stages"]["ranking"]:
        raise ValueError(i)
    if active and (
        plan["candidate"] != r["tracking"]["stages"]["ranking"]
        or plan
        != dict(
            json.loads((WORK / f"shadow-{i}.json").read_bytes())["ranking_trial"],
            applied=True,
        )
    ):
        raise ValueError(i)
    store_result(file, r)


def store_result(file, result):
    if os.getenv("VERIFY029") == "1":
        old = json.loads(file.read_bytes())

        def stable(r):
            if isinstance(r, list):
                return [stable(x) for x in r]
            if isinstance(r, dict):
                return {
                    k: stable(v)
                    for k, v in r.items()
                    if k not in ("call_id", "ms", "elapsed_ms", "seconds")
                }
            return r

        if stable(json.loads(json.dumps(result))) != stable(old):
            raise ValueError("replay drift " + file.name)
        return
    save(file, result)


def beam_data():
    sys.path.insert(0, ".cache/beamdeps")
    import duckdb

    p = Path(".cache/beam100.parquet")
    if (
        hashlib.sha256(p.read_bytes()).hexdigest()
        != "c0519be25907005ba873c927c50877471d550873039d96c041554d0075a78ace"
    ):
        raise ValueError("BEAM hash")
    graph, dense, order = [
        {r["id"]: r[key] for r in lines(BEAM / (name + ".jsonl"))}
        for name, key in [("graph", "refs"), ("hybrid", "dense"), ("ranks", "order")]
    ]
    data = []
    for n, c, raw in duckdb.sql(
        "select conversation_id,chat,probing_questions from '.cache/beam100.parquet' order by conversation_id"
    ).fetchall():
        h = {}
        for s, turns in enumerate(c):
            dt = datetime.strptime(turns[0]["time_anchor"], "%B-%d-%Y").replace(
                tzinfo=UTC
            )
            cleaned = [
                {
                    "role": t["role"],
                    "content": re.sub(r"\s*->->\s*[\d,]+\s*$", "", t["content"]),
                }
                for t in turns
            ]
            for j, text in enumerate(chunks(cleaned)):
                h[f"D{s}:{j}"] = {"text": text, "date": dt.date().isoformat()}
        for cat in (
            "multi_session_reasoning",
            "temporal_reasoning",
            "preference_following",
        ):
            for j, x in enumerate(ast.literal_eval(raw)[cat]):
                key = f"{n}-{cat}-{j}"
                q = x["question"]
                o = order[key]
                if not set(o) <= h.keys() or len(o) != len(set(o)):
                    raise ValueError(key)
                cand, size, info = policy().propose(
                    q, o, graph[key], dense[key], h, ars.depth(q)
                )
                data.append(
                    (
                        key,
                        cat,
                        q,
                        dt.strftime("%Y/%m/%d (%a) 12:00"),
                        h,
                        o,
                        cand,
                        size,
                        info,
                        x["rubric"],
                    )
                )
    if len(data) != 120:
        raise ValueError(len(data))
    return data


def beam(item):
    key, cat, q, stamp, h, o, cand, size, info, rubric = item
    file = WORK / f"beam-{key}.json"
    if file.exists() and os.getenv("VERIFY029") != "1":
        return
    post = trial().wrap(
        Cached(None, 0, Path("benchmarks/results/v010/longmem/closerouter")).post
    )
    prompt = ast.literal_eval(
        Path("benchmarks/scripts/v0.14/eval_beam_v014.py")
        .read_text(encoding="utf8")
        .splitlines()[2]
        .split("=", 1)[1]
    )

    def answer(order, k):
        m = Models(post, 64)
        t = Tracker({v: i for i, v in enumerate(h, 1)})
        m.tracker = t
        result = read_ranked(
            q, stamp, h, order, order[:k], m, t, True, "guarded", "selective"
        )[2]
        a = result["answer"]
        refused = liteftp.refusal(a)
        judge = Models(post, 6)
        score = (
            0
            if refused
            else int(
                judge.chat(1, {"question": q, "rubric": rubric, "answer": a}, prompt)[0]
            )
        )
        return {
            "score": score,
            "answer": a,
            "refused": refused,
            "tracking": {"requests": t.requests},
        }

    b = answer(o, ars.depth(q))
    a = b if o == cand and size == ars.depth(q) else answer(cand, size)
    store_result(
        file,
        {
            "id": key,
            "category": cat,
            "base": b,
            "active": a,
            "ranking_trial": dict(info, original=o, candidate=cand, depth=size),
            "old_depth": ars.depth(q),
        },
    )


def worker(item):
    for attempt in range(3):
        try:
            if item[0] in ("shadow", "active"):
                lme(item)
            else:
                beam(item)
            return None
        except (OSError, ValueError, TimeoutError) as e:
            if attempt == 2 or os.getenv("LIVE029") != "1":
                return str((item[0], item[1], repr(e)))
            time.sleep(2 + attempt)


def main(mode):
    WORK.mkdir(exist_ok=True)
    os.environ.update(
        MEMO_BENCH_EXECUTE="0",
        MEMO_BENCH_TRACK="1",
        MEMO_BENCH_EVENTS="guarded",
        MEMO_BENCH_FACTS="selective",
        MEMO_BENCH_RECOVER="1",
        MEMO_BENCH_FUSION="protected",
        MEMO_BENCH_DIVERSIFY="0",
    )
    if os.getenv("VERIFY029") == "1":
        os.environ["LIVE029"] = "0"
    if mode == "shadow":
        os.environ["LIVE029"] = "0"
    elif len(list(WORK.glob("shadow-*.json"))) != 500:
        raise ValueError("finish shadow first")
    if mode == "beam":
        items = beam_data()
    elif mode in ("shadow", "active"):
        data = json.loads(Path(".cache/lme_s.json").read_bytes())
        baseline = lines(Path(".cache/rc028/default.jsonl"))
        items = [
            (mode, i, x, b)
            for i, (x, b) in enumerate(zip(data, baseline, strict=True), 1)
        ]
        if len(items) != 500:
            raise ValueError("500 required")
    else:
        raise ValueError(mode)
    errors = []
    with ProcessPoolExecutor(int(os.getenv("WORKERS029", "8"))) as pool:
        for i, e in enumerate(pool.map(worker, items), 1):
            if e:
                errors.append(e)
                print(e, flush=True)
            if i % 20 == 0:
                print(i, len(errors), flush=True)
    if errors:
        raise SystemExit(1)
    if mode == "shadow":
        print(
            Counter(
                json.loads(f.read_bytes())["ranking_trial"]["action"]
                for f in WORK.glob("shadow-*.json")
            )
        )


if __name__ == "__main__":
    main(sys.argv[1])
