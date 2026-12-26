"""Offline outcome audit and scoring against the v0.24 predictions."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from .blind023 import BASE, read
from .locks023 import closure
from .score023 import pins, score, summary, verify
from .score024 import usage
from .transfer025 import OUT, WORK, check, load, tasks


def lock(pair):
    job, prior = pair
    uid, _, docs = job
    env, root = uid.split("_", 1)
    expected = closure(load(BASE / (env + ".json")), root)
    names = {p.split("==")[0] for p in expected}
    gold = {i for i, s in enumerate(docs) if s.split()[0] in names}
    trial = load(WORK / "runs" / (uid + ".json"))
    got = pins(json.dumps(trial["pins"]))
    exact = got == expected
    passed = verify(env, uid, "rc025/deterministic", got) if exact else False
    b = prior["combined"]
    return {
        "id": uid,
        "facts": len(gold),
        "baseline": {
            k: b[k]
            for k in (
                "all",
                "win",
                "exact",
                "total_tokens",
                "prompt_tokens",
                "completion_tokens",
            )
        }
        | {"calls": 2},
        "render": {
            "all": int(gold <= set(trial["ids"])),
            "win": int(passed),
            "exact": int(exact),
            "calls": 0,
            "total_tokens": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
        },
    }


def question(x):
    uid = x["id"]
    titles = x["context"]["title"]
    gold = set(x["supporting_facts"]["title"])
    row = {"id": uid, "type": x["type"]}
    trials = load(WORK / "runs" / (uid + ".json"))
    for mode, t in trials.items():
        win, f1 = score(t["answer"], x["answer"])
        row[mode] = {
            "win": win,
            "f1": f1,
            "all": int(gold <= {titles[i] for i in t["ids"]}),
            "calls": len(t["calls"]),
            "changed": int(t.get("changed", False)),
            "retrieval_changed": int(t["ids"] != trials["baseline"]["ids"]),
            "empty": int(not t["answer"]),
            **usage(t),
        }
    return row


def write(name, data):
    (OUT / (name + ".json")).write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n"
    )


def audit(name, rows, prior, save):
    keys = [k for k, v in rows[0].items() if isinstance(v, dict)]
    for r, b in zip(rows, prior, strict=True):
        prev = b["atomic" if name == "qa" else "combined"]
        if r["id"] != b["id"] or any(
            r["baseline"][k] != prev[k] for k in ("win", "all", "total_tokens")
        ):
            raise ValueError("baseline mismatch")
    result = summary(rows, keys)
    if save:
        write(name, result)
        (OUT / (name + ".jsonl")).write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf8", newline="\n"
        )
    elif result != load(OUT / (name + ".json")):
        raise ValueError("aggregate mismatch")
    print(name, result["totals"], flush=True)


if __name__ == "__main__":
    save = sys.argv[1:] == ["--score"]
    if save:
        check()
        OUT.mkdir(parents=True, exist_ok=True)
    for name in ("locks", "qa"):
        prior = read(OUT.parent / "v024" / (name + ".jsonl"))
        if not save:
            rows = read(OUT / (name + ".jsonl"))
        elif name == "qa":
            rows = [question(x) for x in read(BASE / "qa.jsonl")]
        else:
            with ThreadPoolExecutor(5) as pool:
                rows = list(pool.map(lock, zip(tasks(), prior, strict=True)))
        audit(name, rows, prior, save)
    if save:
        attempts = (WORK / "attempts.log").read_text(encoding="ascii").splitlines()
        calls = [
            usage({"usage": load(f)[1]})
            for f in (WORK / "chat").iterdir()
            if f.is_file() and not f.suffix
        ]
        write(
            "cost",
            {
                "attempts": len(attempts),
                "new_responses": len(calls),
                **{k: sum(c[k] for c in calls) for k in calls[0]},
            },
        )
    print(load(OUT / "cost.json"))
