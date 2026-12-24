"""Evaluate selective review on the cached v0.16 outputs."""

from .lme_core import CACHE, chunks, event_day, grade, Models
from .deep_route import review, route
from memo_field.qa import live_post
import json, hashlib, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

cache = CACHE / "review017"
cache.mkdir(exist_ok=True)


def post(path, data):
    if data["model"].startswith("cannbot"):
        data = dict(data, model="cannbot-qwen3.8-max")
    file = cache / hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    if not file.exists():
        if "--execute" not in sys.argv:
            raise ValueError("offline miss")
        result = live_post(path, data)
        file.write_text(json.dumps(result))
    return json.loads(file.read_bytes())


def run(x):
    i = x["question_id"]
    r = base[i]
    q = x["question"]
    p = r["answer"]
    reason = route(q, p, r["prior"])
    score = r["score"]
    a = p
    refs = []
    if reason:
        h = {
            f"D{n}:{j}": dict(date=event_day(x["haystack_dates"][n], None), text=t)
            for n, s in enumerate(x["haystack_sessions"])
            for j, t in enumerate(chunks(s))
        }
        m = Models(post, 6)
        a, refs = review(
            q,
            x["question_date"],
            h,
            r["ranking"],
            r["prior"],
            p,
            lambda data, prompt: m.chat(0, data, prompt)[0],
        )
        if a != p:
            score = grade(x, a, m.chat)
    return dict(
        id=i,
        route=reason,
        answer=a,
        refs=refs,
        score=score,
        old=r["score"],
        changed=a != p,
    )


if __name__ == "__main__":
    base = {
        r["id"]: r for r in map(json.loads, Path(sys.argv[1]).read_bytes().splitlines())
    }
    data = json.loads((CACHE / "lme_s.json").read_bytes())
    print(
        "routed",
        sum(
            bool(
                route(
                    x["question"],
                    base[x["question_id"]]["answer"],
                    base[x["question_id"]]["prior"],
                )
            )
            for x in data
        ),
        flush=True,
    )
    with ThreadPoolExecutor(6) as pool, (cache / "results.jsonl").open("w") as f:
        for r in pool.map(run, data):
            print(json.dumps(r), file=f, flush=True)
            if r["changed"]:
                print(r["id"], r["old"], r["score"], flush=True)
