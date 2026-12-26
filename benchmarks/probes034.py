"""Post-freeze holdout probes with independent request accounting."""

import ast
import datetime
import hashlib
import random
import re
import sys
from pathlib import Path

from memo_field import Field

from .run032 import old, require, row


def probes(policy):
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
            for cat in ("information_extraction", "contradiction_resolution"):
                item = ast.literal_eval(raw)[cat][0]
                q = item["question"]
                hits = field.recall(q, limit=50, mode="graph")["hits"]
                keys = list(h)
                order = [keys[x["id"] - 1] for x in hits]
                require(all(h[k]["text"] == x["body"] for k, x in zip(order, hits)))
                yield row(
                    f"holdout:{num}-{cat}-0",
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


def fixtures(policy, seed):
    rng = random.Random(seed)
    for cat in ("positive", "negative", "unrelated"):
        for i in range(8):
            project = "atlas" + str(rng.randrange(10000, 99999))
            a, b = rng.sample(range(2, 39), 2)
            q = f"How many deliveries did I finish across the {project} local and regional environments in total?"
            texts = [f"user: Unrelated archive {j} closed." for j in range(11)]
            texts[0] = f"user: I finished {a} local deliveries for {project}."
            verb = (
                "finished"
                if cat == "positive"
                else rng.choice(["postponed", "skipped", "abandoned"])
            )
            texts[-1] = f"user: For {project} I {verb} {b} regional deliveries."
            if cat == "unrelated":
                texts[-1] = (
                    f"user: For {project} I reviewed the dashboard. Regional traffic reached {b} cars."
                )
            h = {
                f"D{j}:0": {"text": t, "date": "2026-01-01"}
                for j, t in enumerate(texts)
            }
            answer = a + b if cat == "positive" else a
            yield row(
                f"fixture:{cat}-{i}",
                cat,
                q,
                "2026/01/02",
                h,
                list(h),
                10,
                f"Report {answer} confirmed completed deliveries. Do not count unconfirmed jobs.",
                policy,
            )
