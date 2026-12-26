"""Frozen RC25 evaluation, with explicit opt-in to remote inference."""

import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from threading import Lock

from memo_field import closerouter
from memo_field.field import terms

from .blind023 import BASE, MODEL, build, read
from .trials023 import QA

WORK = Path(".cache/rc026")
OUT = Path("benchmarks/results/v026")
LOG_LOCK = Lock()
MODES = ("atomic", "entity_alias")


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )
    tmp.replace(path)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dataset():
    paths = [WORK / f"block{i}.jsonl" for i in range(100, 600, 100)]
    rows = [x for p in paths for x in read(p)]
    old = read(BASE / "qa.jsonl")
    names = {r["question"].strip().casefold() for r in old + rows}
    if (
        len(rows) != 500
        or len({r["id"] for r in old + rows}) != 600
        or len(names) != 600
    ):
        raise ValueError("overlap or incomplete data")
    for x in rows:
        c = x["context"]
        g = x["supporting_facts"]
        for t, i in zip(g["title"], g["sent_id"], strict=True):
            if not c["sentences"][c["title"].index(t)][i]:
                raise ValueError("invalid supporting fact")
    hashes = [digest(p.read_bytes()) for p in paths]
    if (OUT / "freeze.json").exists() and load(OUT / "freeze.json")["blocks"] != hashes:
        raise ValueError("dataset drift")
    return rows, hashes


def jobs():
    rows, _ = dataset()
    for x in rows:
        c = x["context"]
        docs = [
            title + ": " + " ".join(ss)
            for title, ss in zip(c["title"], c["sentences"], strict=True)
        ]
        yield x["id"], x["question"], docs


def call(stage, prompt, user, live, model=MODEL, cap=1200):
    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": cap,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": user},
        ],
    }
    key = digest(json.dumps(payload).encode())
    path = WORK / stage / (key + ".json")
    if not path.exists():
        if not live:
            raise ValueError("uncached request; --live incurs costs")
        for attempt in range(5):
            with LOG_LOCK, (WORK / f"{stage}.log").open("a", encoding="ascii") as log:
                print(key, file=log)
            try:
                response = closerouter.complete(payload)
                choice = response["choices"][0]
                text = (choice["message"].get("content") or "").strip()
                if not text and choice.get("finish_reason") != "length":
                    raise ValueError("missing response")
                save(
                    path,
                    {
                        "answer": text,
                        "usage": response.get("usage") or {},
                        "finish": choice.get("finish_reason"),
                        "key": key,
                    },
                )
                break
            except (ValueError, HTTPException, OSError):
                if attempt == 4:
                    raise
                time.sleep(2**attempt)
    return load(path)


def predict(job, live):
    uid, q, docs = job
    target = WORK / "predictions" / (uid + ".json")
    if target.exists():
        return
    f = build(docs)
    try:
        result = {}
        for mode in MODES:
            ids = [int(h["source"]) for h in f.recall(q, mode=mode, limit=5)["hits"]]
            user = json.dumps(
                {"task": q, "records": [docs[i] for i in ids]}, ensure_ascii=False
            )
            result[mode] = {"ids": ids, **call("reader", QA, user, live)}
        save(target, result)
    finally:
        f.db.close()


if __name__ == "__main__":
    data, hashes = dataset()
    if sys.argv[1:] == ["check"]:
        print(
            hashes,
            max(len(terms(q, True)) for _, q, _ in jobs()),
            max(len(d) for _, _, docs in jobs() for d in docs),
        )
    else:
        if not (OUT / "freeze.json").exists():
            raise ValueError("missing freeze")
        with ThreadPoolExecutor(int(os.getenv("RC026_WORKERS", "16"))) as pool:
            list(pool.map(lambda job: predict(job, sys.argv[1:] == ["--live"]), jobs()))
