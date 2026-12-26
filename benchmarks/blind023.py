"""Frozen RC22 transfer. Run from repo root. Live execution requires --live."""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path

from memo_field import Field

BASE = Path(".cache/rc023")
MODES = ("none", "graph", "typed", "ppr")
STAMP = "2026-01-01"
MODEL = "cannbot-qwen3.8-flash"


def read(path):
    return [
        json.loads(line) for line in path.read_text(encoding="utf8").split("\n") if line
    ]


def questions():
    rows = read(BASE / "qa.jsonl")
    if len({r["id"] for r in rows}) != 100 or len(rows) != 100:
        raise ValueError("expected 100 unique questions")
    for row in rows:
        ctx = row["context"]
        docs = [
            title + ": " + " ".join(parts)
            for title, parts in zip(ctx["title"], ctx["sentences"], strict=True)
        ]
        yield row["id"], row["question"], docs


def build(docs):
    f = Field(":memory:", "blind", "trial")
    for i, doc in enumerate(docs):
        f.remember(
            doc, session=str(i), source=str(i), key=f"doc{i}", reference_date=STAMP
        )
    return f


def full(job):
    _uid, q, docs = job
    f = build(docs)
    try:
        a = f.ask(
            q, question_date=STAMP, recover=True, events="guarded", facts="selective"
        )
        return {"answer": a["answer"], "usage": a["usage"]}
    finally:
        f.db.close()


def run(name, jobs, worker, workers=6):
    target = BASE / name
    target.mkdir(exist_ok=True)

    def task(job):
        path = target / (job[0] + ".json")
        if path.exists():
            return
        for attempt in range(3):
            try:
                result = worker(job)
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(result), encoding="utf8")
                tmp.replace(path)
                return
            except (OSError, HTTPException, ValueError) as e:
                if attempt == 2:
                    print(job[0], type(e).__name__, flush=True)
                    return job[0]
                else:
                    time.sleep(3 * (attempt + 1))

    with ThreadPoolExecutor(workers) as pool:
        failed = list(filter(None, pool.map(task, jobs)))
        if failed:
            raise RuntimeError(f"{len(failed)} incomplete trials, rerun to resume")


if __name__ == "__main__" and sys.argv[1:] == ["full", "--live"]:
    run("full", questions(), full, 4)
