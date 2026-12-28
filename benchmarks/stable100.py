"""Offline stable-wheel scoring. Run at the repository root with the installed wheel first."""

import ast
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import memo_field
from memo_field import Field, terms
from memo_field.graph import event_day

from . import blind026 as hp
from . import compare_systems as systems
from .engineering import corpus
from .experiment_store import require
from .run032 import store
from .score026 import metrics

WORK = Path(".cache/stable100")
OUT = Path("benchmarks/results/stable100")


def flatten(v):
    if isinstance(v, dict):
        v = list(v.values())
    if isinstance(v, list):
        return {x for child in v for x in flatten(child)}
    return {str(v)}


def conversations():
    sys.path.insert(0, ".cache/beamdeps")
    import duckdb

    for num, chat, raw in duckdb.sql(
        "select conversation_id,chat,probing_questions from '.cache/beam100.parquet' order by conversation_id"
    ).fetchall():
        docs = [
            (
                str(t["id"]),
                str(s),
                datetime.strptime(turns[0]["time_anchor"], "%B-%d-%Y")
                .replace(tzinfo=UTC)
                .date()
                .isoformat(),
                t["role"] + ": " + re.sub(r"\s*->->\s*[\d,]+\s*$", "", t["content"]),
            )
            for s, turns in enumerate(chat)
            for t in turns
        ]
        queries = [
            (cat, x["question"], flatten(x.get("source_chat_ids", [])))
            for cat, items in ast.literal_eval(raw).items()
            for x in items
        ]
        yield "beam", str(num), docs, queries
    for i, history in enumerate(hp.load(Path("locomo10.json"))):
        docs = [
            (
                t["dia_id"],
                k,
                event_day(
                    history["conversation"].get(k + "_date_time", ""), "1970-01-01"
                ),
                t["speaker"] + ": " + t["text"],
            )
            for k, turns in history["conversation"].items()
            if isinstance(turns, list)
            for t in turns
        ]
        queries = [
            (
                str(r["category"]),
                r["question"],
                set(re.findall(r"D\d+:\d+", " ".join(r["evidence"]))),
            )
            for r in history["qa"]
            if r["category"] != 5
        ]
        yield "locomo", str(i), docs, queries
    docs, qs, gold = corpus()
    yield (
        "zh",
        "0",
        [(str(i), str(i), "2026-01-01", t) for i, t in enumerate(docs)],
        [
            ("engineering", q, {str(j) for j in g})
            for q, g in zip(qs, gold, strict=True)
        ],
    )


def retrieve(entry, collect=False):
    name, i, docs, queries = entry
    dates = {k: day for k, _, day, _ in docs}
    ids = set(dates)
    require(len(ids) == len(docs))
    field = Field(":memory:", "eval", name, offline=True)
    rows = []
    try:
        for index, (k, session, day, text) in enumerate(docs):
            for offset in range(0, len(text), 15000):
                chunk = text[offset : offset + 15000].strip()
                if chunk:
                    field.remember(
                        chunk,
                        key=f"turnid{index + 1}x{offset}"
                        if offset
                        else f"turnid{index + 1}",
                        source=k,
                        session=session,
                        reference_date=day,
                    )
        for j, (cat, q, gold) in enumerate(queries):
            r = {"id": f"{i}:{j}", "cat": cat, "n": len(gold)}
            if not gold or not gold <= ids:
                r["skip"] = "empty" if not gold else "unresolved"
            if collect or "skip" not in r:
                if collect:
                    r["question"] = q
                words = terms(q, True)
                if len(words) > 64:
                    q = " ".join(words[:64])
                    r["shortened"] = True
                for mode in ("classic", "graph"):
                    result = field.recall(q, limit=10, mode=mode)["hits"]
                    if collect:
                        r[mode + "_ctx"] = [
                            [dates[v["source"]], v["body"]] for v in result
                        ]
                    sources = [v["source"] for v in result]
                    r[mode] = [len(gold.intersection(sources[:k])) for k in (5, 10)]
            rows.append(r)
        return name, rows
    finally:
        field.db.close()


def hotpot():
    data, _ = hp.dataset()
    grades, checks = [hp.load(hp.WORK / (n + ".json")) for n in ("grades", "checks")]
    rows = []
    for i, (x, (uid, q, docs)) in enumerate(zip(data, hp.jobs(), strict=True), 100):
        old = hp.load(hp.WORK / "predictions" / (uid + ".json"))
        f = hp.build(docs)
        try:
            r = {"id": str(i), "cat": x["type"]}
            gold = set(x["supporting_facts"]["title"])
            r["n"] = len(gold)
            for mode in ("classic", "graph", *hp.MODES):
                ids = [
                    int(hit["source"])
                    for hit in f.recall(q, mode=mode, limit=5)["hits"]
                ]
                r[mode] = [
                    len(gold.intersection(x["context"]["title"][j] for j in ids))
                ]
                if mode in hp.MODES:
                    user = json.dumps(
                        {"task": q, "records": [docs[j] for j in ids]},
                        ensure_ascii=False,
                    )
                    require(
                        old[mode]
                        == {"ids": ids, **hp.call("reader", hp.QA, user, False)}
                    )
            scores = metrics(x, i, grades, checks)
            for mode in hp.MODES:
                r[mode + "_qa"] = {
                    k: scores[mode][k] for k in ("em", "semantic", "checked")
                }
            rows.append(r)
        finally:
            f.db.close()
    return rows


def lme():
    mem = systems.read("comparison/v012/paired500.jsonl")
    rows = []
    for name in ("default", "selective"):
        x = systems.index(hp.read(WORK / (name + ".jsonl")))
        require(set(x) == set(mem) and not any("error" in v for v in x.values()))
        for k, r in sorted(x.items()):
            rows.append(
                {
                    "id": k,
                    "cat": r["category"],
                    "mode": name,
                    "score": r["score"],
                    "absent": k.endswith("_abs"),
                    "refused": bool(r["refused"]),
                    "mem0": mem[k]["score"]["gpt5"],
                }
            )
    return rows


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    require(memo_field.__version__ == "1.0.0")
    print(memo_field.__file__, flush=True)
    store(OUT / "lme.json", lme())
    if "--qa" in sys.argv:
        store(OUT / "hotpot.json", hotpot())
    else:
        groups = {"beam": [], "locomo": [], "zh": []}
        with ProcessPoolExecutor(max_workers=8) as pool:
            for name, rows in pool.map(retrieve, conversations()):
                groups[name].extend(rows)
                print(name, len(groups[name]), flush=True)
        for name, rows in groups.items():
            store(OUT / (name + ".json"), rows)
