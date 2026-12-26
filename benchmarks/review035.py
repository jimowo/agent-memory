"""Audit v0.34 source visibility and manually reviewed response behavior offline."""

import ast
import json
import sqlite3
import sys

from .probes034 import probes
from .run031 import payload
from .run032 import ROOT, Replay, digest, evaluate, old, require, store

OUT = ROOT / "benchmarks/results/v035"


def cached(file):
    db = sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)
    try:
        return {
            k: json.loads(v)
            for k, v in db.execute("select job,data from attempts where state='done'")
        }
    finally:
        db.close()


def review():
    cache = cached(ROOT / ".cache/rc034/blind.sqlite")
    frozen = {
        r["id"]: r
        for r in json.loads((OUT.parent / "v034/blind.json").read_bytes())["paired"]
    }
    sys.path.insert(0, ".cache/beamdeps")
    import duckdb

    source = {
        str(n): (chat, ast.literal_eval(raw)["contradiction_resolution"][0])
        for n, chat, raw in duckdb.sql(
            "select conversation_id,chat,probing_questions from '.cache/beam100.parquet'"
        ).fetchall()
    }
    result = []
    for row in probes(old.contexts):
        if row["cat"] != "contradiction_resolution":
            continue
        key = row["id"]
        n = key.split(":")[1].split("-")[0]
        chat, item = source[n]
        turns = {t["id"]: t["content"] for session in chat for t in session}
        base = row["contexts"]["base"]
        row["contexts"] = dict.fromkeys(old.ARMS, base)
        before = evaluate(Replay(None, cache), row, False)["base"]
        require(
            before == frozen[key]["base"] == frozen[key]["role"] and before["wrong"]
        )
        job = digest(
            [
                "reader",
                payload(
                    old.PROMPT,
                    {"question": row["q"], "date": row["date"], "evidence": base},
                ),
            ]
        )
        answer = cache[job]["text"]
        sides = [
            any(turns[i][:65] in v[1] for i in ids for v in base.values())
            for ids in item["source_chat_ids"].values()
        ]
        require(len(sides) == 2)
        # Human coding of the original outputs, inaccessible to the candidate.
        if not all(sides):
            reason = "missing"
        elif n in ("13", "14"):
            reason = "undetected"
        else:
            reason = "reader"
        result.append(
            {
                "id": key,
                "visible": sides,
                "answer_hash": digest(answer),
                "reason": reason,
            }
        )
    require(len(result) == 20)
    store(OUT / "review.json", result)
    return result


if __name__ == "__main__":
    from collections import Counter

    print(Counter(x["reason"] for x in review()))
