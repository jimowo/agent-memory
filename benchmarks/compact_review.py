"""Evidence-first follow-up experiment. Read only saved model responses and raw statements."""

from .deep_eval import CACHE, cache, post, chunks, event_day, Models, grade
from memo_field.qa import live_post
from .deep_route import review, route
from memo_field.liteftp import refusal
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys, json, re, hashlib

from memo_field.recovery import compact


def send(path, data):
    file = cache / hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    if not file.exists():
        if "--execute" not in sys.argv:
            raise ValueError("offline miss")
        file.write_text(json.dumps(live_post(path, data)))
    return json.loads(file.read_bytes())


def run(x):
    i = x["question_id"]
    b = base[i]
    p = b["answer"]
    q = x["question"]
    stamp = x["question_date"]
    reason = route(q, p, b["prior"])
    a = p
    refs = []
    lite = "--lite" in sys.argv
    if reason and (
        not lite
        or refusal(p)
        or reason in ("preference", "revision")
        or re.search(r"how long have|\$[0-9]", q + " " + p, re.I)
    ):
        h = {
            f"D{n}:{j}": dict(date=event_day(x["haystack_dates"][n], None), text=t)
            for n, s in enumerate(x["haystack_sessions"])
            for j, t in enumerate(chunks(s))
        }
        proposal, _ = (
            (p, [])
            if lite
            else review(
                q,
                stamp,
                h,
                b["ranking"],
                b["prior"],
                p,
                lambda d, t: Models(post, 3).chat(0, d, t)[0],
                strict=False,
            )
        )
        if (
            refusal(p)
            or reason == "preference"
            or proposal != p
            or (lite and (reason == "revision" or p.startswith("$")))
            or re.search(r"weeks? ago|earliest to latest|how long have", q, re.I)
        ) and not (re.search("total|in all", q, re.I) and "$" in p):
            a, refs = compact(
                q,
                stamp,
                h,
                b["ranking"],
                p,
                proposal,
                lambda d, t: Models(send, 3).chat(0, d, t)[0],
            )
    if (
        lite
        and refusal(p)
        and a != p
        and (
            any(not h[k]["text"].startswith("user:") for k in refs)
            or re.search(
                "cannot determine|no mention|does not mention|not enough|not provided",
                a,
                re.I,
            )
        )
    ):
        a, refs = p, []
    score = grade(x, a, Models(post, 4).chat) if a != p else b["score"]
    return dict(
        id=i,
        route=reason,
        old=b["score"],
        score=score,
        changed=a != p,
        answer=a,
        refs=refs,
    )


if __name__ == "__main__":
    base = {
        r["id"]: r for r in map(json.loads, Path(sys.argv[1]).read_bytes().splitlines())
    }
    with (
        ThreadPoolExecutor(6) as pool,
        (cache / ("lite.jsonl" if "--lite" in sys.argv else "compact.jsonl")).open(
            "w"
        ) as f,
    ):
        for r in pool.map(run, json.loads((CACHE / "lme_s.json").read_bytes())):
            print(json.dumps(r), file=f, flush=True)
            if r["changed"]:
                print(r["id"], r["old"], r["score"], flush=True)
