"""RC23 paired ablations. Never call providers without --live."""

import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path

from memo_field import closerouter
from memo_field.dependencies import validate_lock

from .blind023 import BASE, MODEL, build, questions
from .trials023 import LOCK, QA, tasks

WORK = Path(".cache/rc024")
OUT = Path("benchmarks/results/v024")


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def check():
    protocol = Path("benchmarks/protocol023.md").read_text(encoding="utf8")
    for name in ("qa.jsonl", "base.json", "compare.json"):
        if (
            hashlib.sha256((BASE / name).read_bytes()).hexdigest().upper()
            not in protocol
        ):
            raise ValueError("snapshot mismatch")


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
    old = BASE / "chat" / key
    path = old if old.exists() else WORK / "chat" / key
    if not path.exists():
        if not live:
            raise ValueError("missing response; --live may incur costs")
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
    data = load(path)
    return {"answer": data[0], "usage": data[1], "key": key, "old": old.exists()}


def repaired(raw):
    try:
        return json.dumps(validate_lock(raw))
    except ValueError:
        return ""


def run(job, live=False):
    uid, q, docs = job
    agent = "_" in uid
    src = load(BASE / "trials" / (uid + ".json"))["typed" if agent else "graph"]
    prompt = LOCK if agent else QA

    def read(ids, enabled):
        return {
            **src,
            "ids": ids,
            **request(prompt, q, [docs[i] for i in ids], enabled),
        }

    results = {"baseline": read(src["ids"], False)}
    if results["baseline"]["answer"] != src["answer"]:
        raise ValueError("baseline response changed")
    f = build(docs)
    try:
        if agent:
            root = q.split()[1]
            for budget in (15, 128):
                deps = f.dependencies(root, budget=budget)
                ids = list(
                    dict.fromkeys(src["ids"] + [int(h["source"]) for h in deps["hits"]])
                )
                results[f"fill{budget}"] = read(ids[:budget], live)
            for before, after in (("baseline", "repair"), ("fill128", "combined")):
                r = results[before]
                results[after] = {**r, "answer": repaired(r["answer"])}
        else:
            ids = [
                int(h["source"]) for h in f.recall(q, mode="atomic", limit=5)["hits"]
            ]
            results["atomic"] = read(ids, live)
        (WORK / "runs" / (uid + ".json")).write_text(
            json.dumps(results), encoding="utf8"
        )
    finally:
        f.db.close()


if __name__ == "__main__":
    check()
    for folder in ("runs", "chat"):
        (WORK / folder).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as pool:
        list(
            pool.map(
                lambda job: run(job, sys.argv[1:] == ["--live"]),
                [*tasks(), *questions()],
            )
        )
