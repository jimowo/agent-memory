"""Offline metrics and paired outcomes. Never retry on score."""

import json
from concurrent.futures import ThreadPoolExecutor

from .blind023 import BASE, read
from .locks023 import closure
from .score023 import pins, score, summary, verify
from .transfer024 import OUT, WORK, check, load, request
from .trials023 import PLAN, tasks


def usage(trial):
    value = trial["usage"] or {}
    return {
        key: value.get(key, 0)
        for key in ("prompt_tokens", "completion_tokens", "total_tokens")
    } | {"unknown": int(not value.get("total_tokens"))}


def agents(job):
    uid, q, docs = job
    trials = load(WORK / "runs" / (uid + ".json"))
    env, root = uid.split("_", 1)
    expected = closure(load(BASE / (env + ".json")), root)
    names = {p.split("==")[0] for p in expected}
    gold = {i for i, s in enumerate(docs) if s.split()[0] in names}
    plan = request(PLAN, q, [docs[i] for i in trials["baseline"]["first"]], False)
    row = {"id": uid, "facts": len(gold)}
    for mode, t in trials.items():
        got = pins(t["answer"])
        exact = got == expected
        passed = verify(env, uid, "rc024/" + mode, got) if exact else False
        raw = trials[{"repair": "baseline", "combined": "fill128"}.get(mode, mode)]
        row[mode] = {
            "all": int(gold <= set(t["ids"])),
            "hits": len(gold.intersection(t["ids"])),
            "read": len(t["ids"]),
            "win": int(passed),
            "exact": int(exact),
            "empty": int(not raw["answer"]),
            "missing": len(set(expected) - set(got)),
            "extra": len(set(got) - set(expected)),
            "changed": int(t["ids"] != trials["baseline"]["ids"]),
            **{k: v + usage(plan)[k] for k, v in usage(t).items()},
        }
    return row


def question(x):
    uid = x["id"]
    trials = load(WORK / "runs" / (uid + ".json"))
    titles = x["context"]["title"]
    gold = set(x["supporting_facts"]["title"])
    row = {"id": uid, "type": x["type"]}
    for mode, t in trials.items():
        win, f1 = score(t["answer"], x["answer"])
        row[mode] = {
            "win": win,
            "f1": f1,
            "all": int(gold <= {titles[i] for i in t["ids"]}),
            "empty": int(not t["answer"]),
            "changed": int(t["ids"] != trials["baseline"]["ids"]),
            **usage(t),
        }
    return row


def save(name, items):
    old = read(OUT.parent / "v023" / (name + ".jsonl"))
    for r, b in zip(items, old, strict=True):
        base = b["typed" if name == "locks" else "graph"]
        if r["id"] != b["id"] or any(
            r["baseline"][k] != base[k] for k in ("all", "win")
        ):
            raise ValueError("baseline mismatch " + r["id"])
    keys = [m for m in items[0] if isinstance(items[0][m], dict)]
    result = summary(items, keys)
    print(name, result["totals"], flush=True)
    (OUT / (name + ".jsonl")).write_text(
        "".join(json.dumps(r) + "\n" for r in items), encoding="utf8", newline="\n"
    )
    write(name, result)


def write(name, data):
    (OUT / (name + ".json")).write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    check()
    OUT.mkdir(exist_ok=True, parents=True)
    save("qa", [question(x) for x in read(BASE / "qa.jsonl")])
    with ThreadPoolExecutor(5) as pool:
        save("locks", list(pool.map(agents, tasks())))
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
