"""Score released, text-free five-suite records without credentials or remote calls."""

import hashlib
import itertools
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

from .experiment_store import require
from .run032 import store

OUT = Path(__file__).parent / "results" / "five100"
MODES = ("classic", "graph", "default", "enhanced")
COUNTS = {"lme": 500, "hotpot": 500, "locomo": 1540, "beam": 400, "zh": 40}


def explicit(text):
    return bool(
        re.match(
            r"^(?:我?不知道|I (?:do not|don['’]t) know|insufficient information)(?:[.!。！；;]|$)",
            text.strip(),
            re.IGNORECASE,
        )
    )


def export():
    from memo_field.qa import RANK_PATH

    from .five100 import ROOT, closerouter, hp, ident
    from .paired_five100 import PAIR
    from .time_five100 import sample

    jobs = hp.load(ROOT / "jobs.json")
    sampled = {ident(x) for x in sample(jobs)}
    prev = {
        m: {v["id"]: v for v in hp.read(Path(".cache/stable100") / (n + ".jsonl"))}
        for m, n in zip(MODES[2:], ("default", "selective"), strict=True)
    }
    for x in jobs:
        uid = ident(x)
        filename = uid + ".json"
        grade = hp.load(PAIR / "grades" / filename)
        local = hp.load(PAIR / "local" / filename)
        row = {k: x[k] for k in ("name", "id", "cat", "absent")}
        row["n"] = len(set(x["gold"]))
        for m in MODES:
            filename = uid + "_" + m + ".json"
            out = hp.load(PAIR / "results" / filename)
            require(
                hashlib.sha256(out["answer"].strip().encode()).hexdigest()
                == grade[m]["hash"]
            )
            rc = {k: int(grade[m][k]) for k in ("correct", "refused", "empty")}
            rc["raw"] = rc["correct"]
            rc["judge_refusal"] = rc["refused"]
            rc["explicit"] = int(explicit(out["answer"]))
            if rc["explicit"]:
                rc["refused"] = 1
                if not x["absent"]:
                    rc["correct"] = 0
            rc["error"] = int("error" in out)
            rc["hits"] = len(set(x["gold"]).intersection(out["sources"]))
            rc["replay"] = local[m]
            rc["online"] = (
                hp.load(ROOT / "online" / filename)["ms"] if uid in sampled else None
            )
            for key, path in [("reader", closerouter.PATH), ("rank", RANK_PATH)]:
                values = [t for k, t in out["calls"] if k == path]
                require(all(type(v) is int for v in values))
                rc[key] = sum(values)
                if key == "reader":
                    rc["calls"] = len(values)
            if x["name"] == "lme" and m in MODES[2:]:
                old = prev[m][x["id"]]
                rc["previous"] = old["score"]
                rc["unchanged"] = int(old["answer"] == out["answer"])
            row[m] = rc
        yield row


def p95(ms):
    return sorted(ms)[math.ceil(0.95 * len(ms)) - 1]


def stats(rows, emb):
    valid = [x for x in rows if x["n"]]
    result = {
        "n": len(rows),
        "valid": len(valid),
        "absent": sum(x["absent"] for x in rows),
    }
    for m in MODES:
        data = [x[m] for x in rows]
        live = [x["online"] for x in data if x["online"] is not None]
        totals = {
            k: sum(x[k] for x in data)
            for k in (
                "correct",
                "refused",
                "empty",
                "error",
                "raw",
                "judge_refusal",
                "calls",
                "reader",
                "rank",
            )
        }
        totals.update(
            embedding=emb if m in MODES[2:] else 0,
            complete=sum(x[m]["hits"] == x["n"] for x in valid),
            noanswer=sum(x[m]["correct"] for x in rows if x["absent"]),
            replay_ms=p95([x["replay"] for x in data]),
            online_ms=p95(live),
            online_n=len(live),
        )
        totals["tokens"] = totals["reader"] + totals["rank"] + totals["embedding"]
        result[m] = totals
    for a, b in itertools.pairwise(MODES):
        result[a + "_" + b] = {
            "gain": sum(x[a]["correct"] < x[b]["correct"] for x in rows),
            "loss": sum(x[a]["correct"] > x[b]["correct"] for x in rows),
        }
    return result


def score(rows, embedding):
    require(Counter(x["name"] for x in rows) == COUNTS)
    require(len({(x["name"], x["id"]) for x in rows}) == 2980)
    for r in rows:
        require(r["default"]["hits"] == r["enhanced"]["hits"])
        for m in MODES:
            a = r[m]
            require(
                0 <= a["hits"] <= r["n"]
                and a["correct"] in (0, 1)
                and a["refused"] in (0, 1)
            )
            require(a["refused"] == max(a["explicit"], a["judge_refusal"]))
            require(
                a["correct"] == (0 if a["explicit"] and not r["absent"] else a["raw"])
            )
            require(not a["empty"] or not (a["correct"] or a["refused"]))
            require(not a["correct"] or a["refused"] == r["absent"])
            require((a["online"] is None) == (r["classic"]["online"] is None))
    report = {}
    for name in COUNTS:
        subset = [r for r in rows if r["name"] == name]
        report[name] = stats(subset, embedding[name])
        require(report[name]["classic"]["online_n"] == 20)
        if name == "lme":
            for m in MODES[2:]:
                report[name][m].update(
                    previous=sum(r[m]["previous"] for r in subset),
                    unchanged=sum(r[m]["unchanged"] for r in subset),
                    regraded_gain=sum(
                        r[m]["unchanged"] and r[m]["correct"] > r[m]["previous"]
                        for r in subset
                    ),
                    regraded_loss=sum(
                        r[m]["unchanged"] and r[m]["correct"] < r[m]["previous"]
                        for r in subset
                    ),
                )
    report["other"] = stats(
        [r for r in rows if r["name"] != "lme"],
        sum(embedding.values()) - embedding["lme"],
    )
    report["all"] = stats(rows, sum(embedding.values()))
    return report


if __name__ == "__main__":
    if "--export" in sys.argv:
        from .five100 import ROOT

        entries = list(export())
        embed = json.loads((ROOT / "embed.json").read_bytes())
        summary = score(entries, embed)
        store(OUT / "embedding.json", embed)
        store(
            OUT / "scores.jsonl",
            "".join(json.dumps(x, separators=(",", ":")) + "\n" for x in entries),
        )
    rows = [
        json.loads(s)
        for s in (OUT / "scores.jsonl").read_text(encoding="utf8").splitlines()
    ]
    report = score(rows, json.loads((OUT / "embedding.json").read_bytes()))
    store(OUT / "summary.json", report)
    for n, v in report.items():
        print(n, v["n"], [v[m]["correct"] for m in MODES])
