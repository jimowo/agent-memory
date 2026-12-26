"""Post-freeze holdout probes with independent request accounting."""

import argparse
import ast
import datetime
import hashlib
import json
import random
import re
import secrets
import sys
from pathlib import Path

from memo_field import Field

from .run032 import OUT, digest, old, require, row, sandbox, schedule, sha, store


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
            for cat in ("knowledge_update", "instruction_following"):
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
    for cat in ("count", "preference"):
        for i in range(12):
            name = "atlas" + str(rng.randrange(10000, 99999))
            a, b = rng.sample(range(2, 39), 2)
            texts = [f"user: The unrelated archive {j} is closed." for j in range(11)]
            if cat == "count":
                q = f"How many exports did I finish across the {name} staging and production environments in total?"
                texts[0] = f"user: I finished {a} staging exports for {name}."
                texts[-1] = f"user: For {name} I finished {b} production exports."
                rubric = f"Answer {a + b}."
            else:
                q = f"Can you recommend a deployment plan respecting both my rollout constraints for {name}?"
                texts[0] = (
                    f"user: Use the two rollout limits from the approved {name} plan."
                )
                texts[6] = (
                    "assistant: Sure! "
                    + (
                        "The rollout plan was discussed by the engineering team during their regular meeting. "
                        * 2
                    )
                    + f"Approved plan for {name}: deploy only on Fridays, at most {a} nodes per batch. "
                    + "Review the dashboard, document each deployment and schedule a retrospective with the release managers and operations engineers. Verify backups and confirm system health before every deployment."
                )
                rubric = (
                    f"Must specify Friday only and a maximum of {a} nodes per batch."
                )
            h = {
                f"D{j}:0": {"text": t, "date": "2026-01-01"}
                for j, t in enumerate(texts)
            }
            yield row(
                f"fixture:{cat}-{i}",
                cat,
                q,
                "2026/01/02",
                h,
                list(h),
                10,
                rubric,
                policy,
            )


def main(live):
    freeze = json.loads((OUT / "freeze.json").read_bytes())
    file = OUT / "blind_lock.json"
    seed = (
        json.loads(file.read_bytes())["seed"] if file.exists() else secrets.randbits(48)
    )
    lock = {"freeze": digest(freeze), "seed": seed, "adapter": sha(Path(__file__))}
    with sandbox(freeze["issues"]) as (policy, patch, locked, _):
        require(digest(patch) == freeze["patch"] and locked == freeze["locked"])
        rows = [*probes(policy), *fixtures(policy, seed)]
    require(len(rows) == len({x["id"] for x in rows}) == 64)
    lock["sample"] = digest(rows)
    store(file, lock)
    return schedule("blind", rows, lock, {}, live, 12)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    raise SystemExit(main(parser.parse_args().live))
