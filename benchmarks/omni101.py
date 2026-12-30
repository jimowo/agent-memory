"""Regrade saved answers using pinned OmniMemEval templates. No reader calls."""

import ast
import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .dual101 import ROOT, b, original

WORK = Path(".cache/om101")
OUT = Path(__file__).parent / "results" / "omni101"
MODES = ("classic", "graph", "default", "enhanced", "rc")
MODEL = "deepseek-v4-flash"


def prompts():
    raw = (WORK / "prompts.py").read_bytes()
    if (
        hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        != "5e72c6c537b8ccceb4726136047b3c95aee42671"
    ):
        raise ValueError("wrong upstream prompts")
    return {
        n.targets[0].id: ast.literal_eval(n.value)
        for n in ast.parse(raw).body
        if isinstance(n, ast.Assign)
        and "JUDGE" in n.targets[0].id
        and isinstance(n.value, ast.Constant)
    }


def requests(x, t, p):
    q = x["q"]
    if x["name"] == "locomo":
        yield (
            "binary",
            p["JUDGE_SYSTEM_PROMPT"],
            p["JUDGE_PROMPT"].format(question=q, golden_answer=x["answer"], response=t),
        )
    else:
        system = "You are a precise and fair evaluation judge."
        items = x["answer"]["rubric"]
        assert items and isinstance(items, list)
        if x["cat"] == "event_ordering":
            listing = "\n".join(f"{i + 1}. {a}" for i, a in enumerate(items))
            yield (
                "order",
                system,
                p["BEAM_EVENT_ORDERING_JUDGE_PROMPT"].format(
                    question=q, reference_ordering=listing, response=t
                ),
            )
        else:
            for item in items:
                yield (
                    "item",
                    system,
                    p["BEAM_RUBRIC_ITEM_JUDGE_PROMPT"].format(
                        question=q, rubric_item=item, response=t
                    ),
                )


def order(pos):
    found = [v for v in pos if v > 0]
    coverage = len(found) / len(pos)
    if len(found) < 2:
        return coverage / 2
    pairs = [(a > c) - (a < c) for i, a in enumerate(found) for c in found[i + 1 :]]
    den = (len(pairs) * sum(abs(i) for i in pairs)) ** 0.5
    return coverage * (1 - (sum(pairs) / den if den else 0)) / 2


def parse(kind, s, n):
    if kind == "binary":
        label = re.search(r'"label"\s*:\s*"(.*?)"', s)
        if label and label[1].strip().lower() in ("correct", "wrong"):
            return int(label[1].strip().lower() == "correct")
    elif kind == "item":
        m = re.search(r'"?score"?\s*[:=]\s*([0-9.]+)', s)
        if m:
            v = float(m[1])
            return 1 if v >= 0.75 else 0.5 if v >= 0.25 else 0
    else:
        m = re.search(r'\{[^{}]*"positions"\s*:\s*\[.*?\]\s*\}', s, re.DOTALL)
        if m:
            pos = [entry.get("position", -1) for entry in json.loads(m[0])["positions"]]
            return (pos + [-1] * n)[:n]
    raise ValueError("invalid judge label")


def prepare():
    p = prompts()
    pending = {}
    rows = []
    for x in b.hp.load(b.ROOT / "jobs.json"):
        if x["name"] not in ("beam", "locomo"):
            continue
        uid = b.ident(x)
        row = {"id": uid, "cat": x["cat"], "name": x["name"]}
        answers = [original(x, m) for m in MODES[:-1]] + [
            b.hp.load(ROOT / "3" / (uid + ".json"))
        ]
        for m, v in zip(MODES, answers, strict=True):
            ids = row[m] = []
            for kind, system, user in requests(x, v["answer"], p):
                key = hashlib.sha256(
                    json.dumps([MODEL, kind, system, user]).encode()
                ).hexdigest()
                ids.append(key)
                pending[key] = (
                    kind,
                    system,
                    user,
                    len(x["answer"]["rubric"]) if kind == "order" else 0,
                )
        rows.append(row)
    assert len(rows) == 1940
    print(
        "unique calls",
        len(pending),
        "total",
        sum(len(r[m]) for r in rows for m in MODES),
        flush=True,
    )
    b.hp.save(WORK / "manifest.json", rows)
    return pending


def run(pair):
    key, (kind, system, user, n) = pair
    path = WORK / "labels" / (key + ".json")
    if path.exists():
        return True
    try:
        for cap in (2048, 4096):
            result = b.hp.call("omni101", system, user, b.LIVE, model=MODEL, cap=cap)
            try:
                label = parse(kind, result["answer"], n)
                b.hp.save(
                    path,
                    {
                        "score": label,
                        "tokens": result["usage"].get("total_tokens"),
                        "kind": kind,
                    },
                )
                return True
            except ValueError:
                if cap == 4096:
                    raise
    except (ValueError, OSError) as exc:
        print(key[:10], str(exc)[:60], flush=True)
        return False


if __name__ == "__main__":
    pending = prepare()
    if b.LIVE:
        workers = (
            int(sys.argv[sys.argv.index("--workers") + 1])
            if "--workers" in sys.argv
            else 10
        )
        for attempt in range(3):
            failures = 0
            todo = [
                a
                for a in pending.items()
                if not (WORK / "labels" / (a[0] + ".json")).exists()
            ]
            if not todo:
                break
            print("remaining", len(todo), flush=True)
            with ThreadPoolExecutor(workers) as pool:
                for i, ok in enumerate(pool.map(run, todo), 1):
                    failures = 0 if ok else failures + 1
                    if failures >= 20:
                        pool.shutdown(wait=False, cancel_futures=True)
                        raise RuntimeError("service unavailable")
                    if i % 100 == 0:
                        print(i, flush=True)
