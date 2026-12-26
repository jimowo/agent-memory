"""Recompute public paired summaries without model calls or a private dataset."""

import json
import math
import sys
from collections import Counter
from pathlib import Path

from .rank029 import OUT, WORK, lines


def check(value):
    if not value:
        raise ValueError("v0.29 pairing mismatch")


def compact(row):
    req = row["tracking"]["requests"]
    check(row["score"] in (0, 1) and all(isinstance(r["tokens"], int) for r in req))
    return {
        "score": row["score"],
        "refused": row["refused"],
        "calls": len(req),
        "tokens": sum(r["tokens"] for r in req),
        "ars": sum(r["tokens"] for r in req if r["stage"] == "ars"),
    }


def pair(index, cat, b, a, plan, depth):
    change = plan["candidate"] != plan["original"] or depth != plan["depth"]
    check(sorted(plan["candidate"]) == sorted(plan["original"]))
    if not change:
        check(b["answer"] == a["answer"] and compact(b) == compact(a))
    return {
        "index": index,
        "category": cat,
        "route": plan["task"],
        "action": plan["action"],
        "probability": plan["probability"],
        "mass": plan["mass"],
        "interval": plan["interval"],
        "depth": depth,
        "new_depth": plan["depth"],
        "changed": change,
        "answer_changed": b["answer"] != a["answer"],
        "base": compact(b),
        "active": compact(a),
    }


def write(name, data):
    (OUT / name).write_text(
        "".join(json.dumps(r) + "\n" for r in data), encoding="utf8", newline="\n"
    )


def build():
    OUT.mkdir(exist_ok=True)
    lme = []
    data = json.loads(Path(".cache/lme_s.json").read_bytes())
    for i, r in enumerate(lines(Path(".cache/rc028/default.jsonl")), 1):
        b, a = [
            json.loads((WORK / f"{arm}-{i}.json").read_bytes())
            for arm in ("shadow", "active")
        ]
        check(
            a["id"] == b["id"] == r["id"]
            and r["tracking"]["stages"] == b["tracking"]["stages"]
            and all(
                r[k] == b[k]
                for k in ("usage", "answer", "score", "refused", "judge_calls")
            )
        )
        plan = b["ranking_trial"]
        check(a["ranking_trial"] == dict(plan, applied=True))
        check(
            a["tracking"]["stages"]["ranking"] == plan["candidate"]
            and len(a["initial"]) == plan["depth"]
        )
        item = pair(i, b["category"], b, a, plan, len(b["initial"]))
        x = data[i - 1]
        check(x["question_id"] == a["id"])
        gold = set(x["answer_session_ids"])

        def support(refs, x=x, gold=gold):
            return {
                x["haystack_session_ids"][int(k[1:].split(":")[0])] for k in refs
            } & gold

        item.update(
            base_coverage=len(support(b["initial"])),
            active_coverage=len(support(a["initial"])),
            gold=len(gold),
            prior_changed=b["prior"] != a["prior"],
            base_corrected=b["prior"] != b["answer"],
            active_corrected=a["prior"] != a["answer"],
            base_cited=bool(b["citations"]),
            active_cited=bool(a["citations"]),
        )
        lme.append(item)
    beam = []
    for f in sorted(WORK.glob("beam-*.json")):
        r = json.loads(f.read_bytes())
        beam.append(
            pair(
                r["id"],
                r["category"],
                r["base"],
                r["active"],
                r["ranking_trial"],
                r["old_depth"],
            )
        )
    check(len(lme) == 500 and len(beam) == 120)
    check(
        {r["id"] for r in lines(Path(".cache/rc028/default.jsonl"))}.isdisjoint(
            r["index"] for r in beam
        )
    )
    write("lme.jsonl", lme)
    write("beam.jsonl", beam)
    write(
        "calls.jsonl",
        [
            {k: r.get(k) for k in ("model", "tokens", "seconds")}
            for f in sorted(WORK.glob("calls-*.jsonl"))
            for r in lines(f)
        ],
    )


def summary(rows):
    metrics = {
        "n": len(rows),
        "actions": dict(Counter(r["action"] for r in rows)),
        "changed": sum(r["changed"] for r in rows),
        "answers": sum(r["answer_changed"] for r in rows),
    }
    for arm in ("base", "active"):
        metrics[arm] = {
            k: sum(r[arm][k] for r in rows)
            for k in ("score", "refused", "calls", "tokens", "ars")
        }
    for name, v in (("lost", 1), ("gained", 0)):
        metrics[name] = [
            r["index"]
            for r in rows
            if r["base"]["score"] == v and r["active"]["score"] != v
        ]
    metrics["new_wrong"] = [
        r["index"]
        for r in rows
        if (r["base"]["score"] or r["base"]["refused"])
        and not r["active"]["score"]
        and not r["active"]["refused"]
    ]
    if "gold" in rows[0]:
        metrics["losses_with_less_coverage"] = sum(
            r["index"] in metrics["lost"] and r["base_coverage"] > r["active_coverage"]
            for r in rows
        )
        metrics["losses_with_more_coverage"] = sum(
            r["index"] in metrics["lost"] and r["base_coverage"] < r["active_coverage"]
            for r in rows
        )
        metrics["session_losses"] = sum(
            r["base_coverage"] > r["active_coverage"] for r in rows
        )
        metrics["session_gains"] = sum(
            r["base_coverage"] < r["active_coverage"] for r in rows
        )
        metrics["unchanged_prior_losses"] = sum(
            not r["prior_changed"] and r["index"] in metrics["lost"] for r in rows
        )
    return metrics


def audit():
    result = {}
    for ds, n in (("lme", 500), ("beam", 120)):
        rows = lines(OUT / f"{ds}.jsonl")
        check(len(rows) == len({r["index"] for r in rows}) == n)
        for r in rows:
            check(0 < r["probability"] <= 1 and 0 < r["new_depth"] <= r["depth"])
            check(r["changed"] == (r["action"] in ("trim", "protect", "explore")))
            check(
                r["changed"] or (not r["answer_changed"] and r["base"] == r["active"])
            )
            for arm in ("base", "active"):
                check(
                    r[arm]["score"] in (0, 1)
                    and 0 <= r[arm]["ars"] <= r[arm]["tokens"]
                    and r[arm]["calls"] > 0
                )
        if ds == "lme":
            old = lines(Path("benchmarks/results/v028/regression.jsonl"))
            check(
                all(
                    r["index"] == i and r["base"]["score"] == b["score"]
                    for i, (r, b) in enumerate(zip(rows, old, strict=True), 1)
                )
            )
        else:
            check(
                Counter(r["category"] for r in rows)
                == {
                    "multi_session_reasoning": 40,
                    "temporal_reasoning": 40,
                    "preference_following": 40,
                }
            )
        result[ds] = {"all": summary(rows)}
        for key in sorted({r["category"] for r in rows}):
            result[ds][key] = summary([r for r in rows if r["category"] == key])
        for task in sorted({r["route"] for r in rows}):
            result[ds]["route_" + task] = summary(
                [r for r in rows if r["route"] == task]
            )
        for action in sorted({r["action"] for r in rows}):
            result[ds]["action_" + action] = summary(
                [r for r in rows if r["action"] == action]
            )
    result["live"] = {}
    calls = lines(OUT / "calls.jsonl")
    for model in sorted({r["model"] for r in calls}):
        c = [r for r in calls if r["model"] == model]
        t = sorted(r["seconds"] for r in c if r["tokens"] is not None)
        result["live"][model] = {
            "attempts": len(c),
            "unknown": len(c) - len(t),
            "tokens": sum(r["tokens"] or 0 for r in c),
            "p95": t[math.ceil(0.95 * len(t)) - 1] if t else None,
        }
    result["promote"] = all(
        not result[k]["all"]["lost"]
        and result[k][p]["active"]["tokens"] < result[k][p]["base"]["tokens"]
        for k, p in (
            ("lme", "single-session-preference"),
            ("beam", "preference_following"),
        )
    )
    return result


if __name__ == "__main__":
    file = OUT / "summary.json"
    if sys.argv[1:] == ["--build"]:
        build()
        file.write_text(
            json.dumps(audit(), indent=2) + "\n", encoding="utf8", newline="\n"
        )
    report = audit()
    check(report == json.loads(file.read_bytes()))
    for ds in ("lme", "beam"):
        for k, v in report[ds].items():
            print(
                ds,
                k,
                v["n"],
                v["base"]["score"],
                v["active"]["score"],
                len(v["lost"]),
                len(v["gained"]),
                v["base"]["tokens"],
                v["active"]["tokens"],
            )
    print(report["live"], report["promote"])
