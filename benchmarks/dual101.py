"""Blind independent grading, reusing the released protocol for both models."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

from .judge_five100 import PROMPT
from .paired_five100 import PAIR, b
from .score_five100 import OUT, explicit

ROOT = b.ROOT / "rc101"
SECOND = "glm-5.3-flash"


def frozen():
    data = (OUT / "scores.jsonl").read_bytes().replace(b"\r\n", b"\n")
    if (
        hashlib.sha256(data).hexdigest()
        != "cdbc0dc233ea432e93704d21ce1f69428d1b384c75ccb3ba63f377c9711520ef"
    ):
        raise ValueError("v1.0.0 score file changed")
    return {b.ident(x): x for x in map(json.loads, data.splitlines())}


def grade(x, texts, model):
    uid = b.ident(x)
    items = sorted(
        {t.strip() for t in texts},
        key=lambda t: hashlib.sha256((uid + t).encode()).digest(),
    )
    labels = {"": 0, "insufficient information": 2}
    answers = {chr(65 + i): t for i, t in enumerate(items) if t not in labels}
    if answers:
        user = json.dumps(
            {
                "question": x["q"],
                "reference": x["answer"],
                "unanswerable": x["absent"],
                "candidates": answers,
            },
            ensure_ascii=False,
        )
        for i in range(3):
            r = b.hp.call(
                "dual101",
                PROMPT + "\n" * i,
                user,
                b.LIVE,
                model=model,
                cap=1024 * (i + 1),
            )
            s = r["answer"]
            try:
                obj = json.loads(s[s.index("{") : s.rindex("}") + 1])
                if (
                    isinstance(obj, dict)
                    and obj.keys() == answers.keys()
                    and all(type(v) is int and v in (0, 1, 2) for v in obj.values())
                ):
                    labels.update({t: obj[k] for k, t in answers.items()})
                    break
            except ValueError:
                continue
        else:
            raise ValueError("judge format " + uid)

    def score(t):
        v = labels[t.strip()]
        return [
            int(v == (2 if x["absent"] else 1) and (x["absent"] or not explicit(t))),
            int(v == 2 or explicit(t)),
        ]

    return [score(t) for t in texts]


def original(x, m):
    return b.hp.load(PAIR / "results" / (b.ident(x) + "_" + m + ".json"))


def baseline(x):
    dest = ROOT / "second" / (b.ident(x) + ".json")
    if not dest.exists():
        b.hp.save(
            dest,
            grade(x, [original(x, m)["answer"] for m in ("graph", "default")], SECOND),
        )


def batch(fn, jobs, n=8):
    def run(x):
        try:
            fn(x)
            return True
        except (ValueError, OSError) as exc:
            print(b.ident(x), str(exc)[:80], flush=True)
            return False

    missing = failures = 0
    with ThreadPoolExecutor(n) as pool:
        for i, ok in enumerate(pool.map(run, jobs)):
            missing += not ok
            failures = 0 if ok else failures + 1
            if failures >= 12:
                pool.shutdown(wait=False, cancel_futures=True)
                raise RuntimeError("service unavailable")
            if i % 50 == 0:
                print(i + 1, flush=True)

    if missing:
        raise RuntimeError(f"{missing} incomplete jobs; rerun to resume")


if __name__ == "__main__":
    frozen()
    batch(baseline, b.hp.load(b.ROOT / "jobs.json"))
