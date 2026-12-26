"""Run the registered development experiment. No network unless --live is set."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from memo_field import closerouter, liteftp

from .experiment_store import digest, require
from .memory030 import sha
from .scheduler031 import Budget, Scheduler, select
from .trials031 import ARMS, BASE, JUDGE, PROMPT, dataset

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / ".cache/rc031"
OUT = HERE / "results/v031"


def payload(prompt, body, judge=False):
    return {
        "model": closerouter.JUDGE if judge else closerouter.QA,
        "temperature": 0,
        "max_tokens": 32 if judge else 4096,
        **({} if judge else {"reasoning_effort": "low"}),
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(body, ensure_ascii=False)},
        ],
    }


def evaluate(engine, row, live):
    def call(kind, data):
        return engine.request(kind, data, closerouter.complete, live)

    result = {"id": row["id"], "cat": row["cat"], "risk": row["risk"]}
    offset = int(digest(row["id"])[:8], 16) % len(ARMS)
    for arm in ARMS[offset:] + ARMS[:offset]:
        evidence = row["contexts"][arm]
        answer = call(
            "reader",
            payload(
                PROMPT,
                {"question": row["q"], "date": row["date"], "evidence": evidence},
            ),
        )
        text = answer["text"]
        valid = bool(text and answer["finish"] == "stop")
        refused = bool(valid and liteftp.refusal(text))
        score = 0
        if valid and not refused:
            score = int(
                call(
                    "judge",
                    payload(
                        JUDGE,
                        {
                            "question": row["q"],
                            "reference": row["rubric"],
                            "response": text,
                        },
                        True,
                    ),
                )["text"]
            )
        result[arm] = {
            "changed": evidence != row["contexts"][BASE],
            "score": score,
            "wrong": bool(valid and not refused and not score),
            "refused": refused,
            "invalid": not valid,
            "tokens": answer["tokens"],
            "ms": answer["ms"],
        }
    return result


def run(live=False, pilot=False, abandon=None):
    rows, stats, previous = dataset()
    pre = json.loads((OUT / "preflight.json").read_bytes())["attempts"]
    budget = Budget(
        calls=380 - len(pre),
        tokens=2_000_000 - sum(r["charge"] for r in pre),
        seconds=3000,
    )
    manifest = {
        "parent": previous["parent"],
        "proposals": previous["next"],
        "sample": digest(rows),
        "structural": stats,
        "protocol": sha(HERE / "protocol031.md"),
        "models": [closerouter.QA, closerouter.JUDGE],
        "code": {
            k: sha(HERE / k) for k in ("scheduler031.py", "trials031.py", "run031.py")
        },
        "budget": asdict(budget),
    }
    WORK.mkdir(parents=True, exist_ok=True)
    groups = [[r for r in rows if r["risk"] == flag] for flag in (True, False)]
    engine = Scheduler(WORK / "paired.sqlite", manifest, budget)
    try:
        if abandon is not None:
            engine.abandon(abandon)
        result = engine.execute(
            groups[:1] if pilot else groups,
            lambda r: evaluate(engine, r, live),
            workers=14,
        )
        calls = [
            dict(r)
            for r in engine.db.execute(
                "SELECT id,kind,state,charge,elapsed FROM attempts ORDER BY id"
            )
        ]
    finally:
        engine.close()
    print(
        "attempts", len(calls), "charged or reserved", sum(c["charge"] for c in calls)
    )
    if result["status"] != "complete":
        print(result)
        return 1
    decision = select(result["rows"], ARMS, [r["id"] for r in rows])
    if pilot:
        require(decision["winner"] is None)
        print("pilot", len(result["rows"]), decision)
        return 0
    require(
        decision["status"] == "complete" and all(c["state"] != "pending" for c in calls)
    )
    print(decision)
    OUT.mkdir(exist_ok=True)
    for name, data in [
        ("manifest", manifest),
        ("paired", result["rows"]),
        ("calls", calls),
        ("summary", decision),
    ]:
        path = OUT / (name + ".json")
        if path.exists():
            require(json.loads(path.read_bytes()) == data)
        else:
            path.write_text(
                json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n"
            )
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live", action="store_true")
    p.add_argument("--pilot", action="store_true")
    p.add_argument(
        "--abandon",
        type=int,
        help="Mark an orphaned request unknown, retaining the full reservation",
    )
    args = p.parse_args()
    raise SystemExit(run(args.live, args.pilot, args.abandon))
