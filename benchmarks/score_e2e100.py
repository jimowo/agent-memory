"""Recompute paired answer and evidence transitions from public, text-free records."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from .experiment_store import require
from .run032 import store

OUT = Path(__file__).parent / "results/stable100"
SIZES = {"zh": 40, "beam": 400, "locomo": 1540}
MODES = ("classic", "graph")


def token_f1(text, gold):
    def words(value):
        return Counter(re.findall(r"\w+", str(value).casefold()))

    a, b = words(text), words(gold)
    return 2 * sum((a & b).values()) / max(1, sum(a.values()) + sum(b.values()))


def export(name):
    from .e2e100 import BASE, hp, references

    refs = dict(references()) if name == "locomo" else {}

    rows = []
    for r in json.loads((OUT / (name + ".json")).read_bytes()):
        uid = name + r["id"].replace(":", "_") + ".json"
        data = hp.load(BASE / "final" / uid)
        require((data["id"], data["cat"], data["name"]) == (r["id"], r["cat"], name))
        row = {"id": r["id"]}
        for m in MODES:
            a = data["answers"][m]
            refusal = bool(
                re.match(
                    r"^(?:我?不知道|I (?:do not|don['’]t) know)(?:[.。；,，!！\s]|$)",
                    a["answer"],
                    re.IGNORECASE,
                )
            )
            blocked = refusal and r["cat"] != "abstention"
            row[m] = {
                "raw": data["scores"][m],
                "refusal": refusal,
                "second": m in data["second"],
                "score": data["scores"][m] if a["answer"] and not blocked else 0,
                "empty": not a["answer"],
                "retry": m in data["retries"],
                "length": a["finish"] == "length",
            }
            if name == "locomo" and "skip" not in r:
                row[m]["f1"] = token_f1(a["answer"], refs[name, r["id"]][1])
        rows.append(row)
    store(OUT / (name + "_qa.json"), rows)


def paired(rows):
    c = sum(r["classic"]["score"] for r in rows)
    g = sum(r["graph"]["score"] for r in rows)
    win = sum(r["graph"]["score"] > r["classic"]["score"] for r in rows)
    return {"n": len(rows), "classic": c, "graph": g, "gain": win, "loss": win + c - g}


def score(name):
    rows = json.loads((OUT / (name + "_qa.json")).read_bytes())
    ref = {r["id"]: r for r in json.loads((OUT / (name + ".json")).read_bytes())}
    require(len(rows) == len(ref) == len({r["id"] for r in rows}) == SIZES[name])
    groups = {"00": [], "01": [], "10": [], "11": []}
    valid = []
    cats = {}
    for r in rows:
        x = ref[r["id"]]
        for m in MODES:
            a = r[m]
            require(a["raw"] in (0, 1) and (not a["second"] or a["retry"]))
            blocked = a["empty"] or (a["refusal"] and x["cat"] != "abstention")
            require(a["score"] == (0 if blocked else a["raw"]))
        cats.setdefault(x["cat"], []).append(r)
        if "skip" not in x:
            valid.append(r)
            key = "".join(str(int(x[m][1] == x["n"])) for m in MODES)
            groups[key].append(r)
    f1 = {}
    if name == "locomo":
        old = [
            json.loads(line)
            for line in (OUT.parent / "comparison/scores.jsonl")
            .read_text(encoding="utf8")
            .splitlines()
        ]
        require(
            all(
                o["i"] == i and str(o["category"]) == ref[r["id"]]["cat"]
                for i, (r, o) in enumerate(zip(valid, old, strict=True), 1)
            )
        )
        f1 = {m: sum(r[m]["f1"] for r in valid) / len(valid) for m in MODES}
        for m in ("Memobase", "Mem0-platform"):
            f1[m] = sum(o["f1"][m] for o in old) / len(old)
    return {
        "token_f1": f1,
        "all": paired(rows),
        "valid": paired(valid),
        "nonempty": paired([r for r in rows if all(not r[m]["empty"] for m in MODES)]),
        "coverage": {k: paired(v) for k, v in groups.items()},
        "category": {k: paired(v) for k, v in sorted(cats.items())},
        "outputs": {
            m: {
                k: sum(r[m][k] for r in rows)
                for k in ("empty", "retry", "length", "raw", "refusal", "second")
            }
            for m in MODES
        },
    }


if __name__ == "__main__":
    report = {}
    for name in SIZES:
        if "--export" in sys.argv:
            export(name)
        report[name] = score(name)
        print(
            name, report[name]["all"], report[name]["coverage"], report[name]["outputs"]
        )
    store(OUT / "qa_summary.json", report)
