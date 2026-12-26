"""Post-freeze holdout probes with independent request accounting."""

import ast
import datetime
import hashlib
import re
import sys
from pathlib import Path

from memo_field import Field

from .run032 import old, require, row


def probes(policy, index):
    file = Path(".cache/beam100.parquet")
    require(
        hashlib.sha256(file.read_bytes()).hexdigest()
        == "c0519be25907005ba873c927c50877471d550873039d96c041554d0075a78ace"
    )
    sys.path.insert(0, ".cache/beamdeps")
    import duckdb

    items = duckdb.sql(
        "select conversation_id,chat,probing_questions from '.cache/beam100.parquet' order by conversation_id"
    ).fetchall()
    for num, chat, raw in items:
        field = Field(":memory:", "eval", "blind")
        try:
            h = {}
            for s, turns in enumerate(chat):
                stamp = (
                    datetime.datetime.strptime(turns[0]["time_anchor"], "%B-%d-%Y")
                    .replace(tzinfo=datetime.UTC)
                    .strftime("%Y/%m/%d (%a) 12:00")
                )
                day = old.event_day(stamp, None)
                clean = [
                    {
                        "role": t["role"],
                        "content": re.sub(r"\s*->->\s*[\d,]+\s*$", "", t["content"]),
                    }
                    for t in turns
                ]
                for i, text in enumerate(old.chunks(clean)):
                    h[f"D{s}:{i}"] = {"text": text, "date": day}
                    field.remember(
                        text,
                        session=str(s),
                        source=str(s),
                        key=f"turn{s}x{i}x0",
                        reference_date=day,
                    )
            for cat in (
                ("information_extraction", "contradiction_resolution")
                if index
                else ("contradiction_resolution",)
            ):
                item = ast.literal_eval(raw)[cat][index]
                q = item["question"]
                hits = field.recall(q, limit=50, mode="graph")["hits"]
                keys = list(h)
                order = [keys[x["id"] - 1] for x in hits]
                require(all(h[k]["text"] == x["body"] for k, x in zip(order, hits)))
                yield row(
                    f"holdout:{num}-{cat}-{index}",
                    cat,
                    q,
                    stamp,
                    h,
                    order,
                    old.ars.depth(q),
                    item["rubric"],
                    policy,
                )
        finally:
            field.db.close()
