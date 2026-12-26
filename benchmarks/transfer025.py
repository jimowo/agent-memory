"""Paired v0.25 predictions. No gold inputs; network disabled unless --live."""

import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path

from memo_field import closerouter
from memo_field.review import review

from .blind023 import BASE, MODEL, build, questions
from .transfer024 import WORK as OLD
from .transfer024 import check, load
from .trials023 import QA, tasks

WORK = Path(".cache/rc025")
OUT = Path("benchmarks/results/v025")


def request(prompt, q, records, live):
    payload = {
        "model": MODEL,
        "temperature": 0,
        "max_tokens": 1200,
        "messages": [
            {"role": "system", "content": prompt},
            {
                "role": "user",
                "content": json.dumps(
                    {"task": q, "records": records}, ensure_ascii=False
                ),
            },
        ],
    }
    key = hashlib.sha256(json.dumps(payload).encode()).hexdigest()
    path = next(
        (d / "chat" / key for d in (BASE, OLD, WORK) if (d / "chat" / key).exists()),
        WORK / "chat" / key,
    )
    if not path.exists():
        if not live:
            raise ValueError("missing response; --live incurs costs")
        for attempt in range(3):
            with (WORK / "attempts.log").open("a", encoding="ascii") as log:
                print(key, file=log)
            try:
                response = closerouter.complete(payload)
                choice = response["choices"][0]
                text = (choice["message"].get("content") or "").strip()
                if not text and choice.get("finish_reason") != "length":
                    raise ValueError("missing content")
                tmp = path.with_suffix(".tmp")
                tmp.write_text(
                    json.dumps(
                        [text, response.get("usage"), choice.get("finish_reason")]
                    ),
                    encoding="utf8",
                )
                tmp.replace(path)
                break
            except (HTTPException, OSError, ValueError):
                if attempt == 2:
                    raise
                time.sleep(3)
    text, usage, *_ = load(path)
    return {"answer": text, "usage": usage, "key": key}


def predict(job, live):
    uid, q, docs = job
    prior = load(OLD / "runs" / (uid + ".json"))["atomic"]
    field = build(docs)
    try:
        alias = [
            int(h["source"])
            for h in field.recall(q, mode="entity_alias", limit=5)["hits"]
        ]
        new = [
            int(h["source"]) for h in field.recall(q, mode="entity", limit=5)["hits"]
        ]
    finally:
        field.db.close()
    results = {}
    for name, second, ids in (
        ("baseline", "review", prior["ids"]),
        ("entity", "combined", new),
        ("alias", "guarded", alias),
    ):
        records = [docs[i] for i in ids]
        first = request(QA, q, records, live)
        if name == "baseline" and first["answer"] != prior["answer"]:
            raise ValueError("baseline changed")
        calls = [first["key"]]
        usage = first["usage"].copy()
        results[name] = {
            "ids": ids,
            "answer": first["answer"],
            "calls": calls.copy(),
            "usage": usage.copy(),
        }

        def chat(prompt, task, data, calls=calls, usage=usage):
            response = request(prompt, task, data, live)
            calls.append(response["key"])
            for k in ("prompt_tokens", "completion_tokens", "total_tokens"):
                usage[k] += response["usage"][k]
            return response["answer"]

        results[second] = {
            "ids": ids,
            **review(q, first["answer"], records, chat, name == "alias"),
            "calls": calls,
            "usage": usage,
        }
    (WORK / "runs" / (uid + ".json")).write_text(json.dumps(results), encoding="utf8")


def render(job):
    uid, q, docs = job
    f = build(docs)
    try:
        result = f.render_lock(q.split()[1], budget=128)
        lookup = dict(f.db.execute("SELECT id,source FROM memories"))
        result["ids"] = [int(lookup[i]) for i in result["evidence"]]
        (WORK / "runs" / (uid + ".json")).write_text(
            json.dumps(result), encoding="utf8"
        )
    finally:
        f.db.close()


if __name__ == "__main__":
    check()
    for folder in ("runs", "chat"):
        (WORK / folder).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as pool:
        list(
            pool.map(lambda job: predict(job, sys.argv[1:] == ["--live"]), questions())
        )
    for item in tasks():
        render(item)
