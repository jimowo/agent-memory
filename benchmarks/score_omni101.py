"""Offline reproduction of two OmniMemEval-style scores and paired comparisons."""

import json
import random
import sys
from collections import Counter, defaultdict
from statistics import fmean

from .omni101 import MODEL, MODES, OUT, WORK, b, order


def export():
    rows = b.hp.load(WORK / "manifest.json")
    ids = sorted({k for r in rows for m in MODES for k in r[m]})
    labels = {k: b.hp.load(WORK / "labels" / (k + ".json")) for k in ids}
    assert len(labels) == 7271
    result = []
    for r in rows:
        row = {k: r[k] for k in ("name", "cat", "id")}
        for m in MODES:
            row[m] = [labels[k]["score"] for k in r[m]]
        result.append(row)
    return result, {
        "model": MODEL,
        "calls": len(labels),
        "tokens": sum(v["tokens"] for v in labels.values()),
        "kinds": dict(Counter(v["kind"] for v in labels.values())),
    }


def points(r, m):
    values = r[m]
    if r["cat"] == "event_ordering":
        assert len(values) == 1 and values[0] and all(type(v) is int for v in values[0])
        return order(values[0])
    assert values and all(v in (0, 0.5, 1) for v in values)
    if r["name"] == "locomo":
        assert len(values) == 1 and values[0] != 0.5
    return fmean(values)


def paired(rows, left, right):
    # Sample whole conversations to preserve dependence among their questions.
    rng = random.Random(101)
    diffs = defaultdict(list)
    for r in rows:
        diffs[r["id"].rsplit("_", 1)[0]].append(points(r, right) - points(r, left))
    groups = [(len(x), sum(x)) for x in diffs.values()]
    draws = []
    for _ in range(10000):
        sample = rng.choices(groups, k=len(groups))
        draws.append(sum(t for n, t in sample) / sum(n for n, t in sample))
    draws.sort()
    changes = [v for group in diffs.values() for v in group]
    return {
        "delta": round(100 * fmean(changes), 4),
        "up": sum(v > 0 for v in changes),
        "down": sum(v < 0 for v in changes),
        "groups": len(groups),
        "interval": [round(100 * draws[i], 3) for i in (249, 9749)],
    }


def summary(rows):
    assert len(rows) == len({r["id"] for r in rows}) == 1940
    out = {}
    for name, n in (("beam", 400), ("locomo", 1540)):
        data = [r for r in rows if r["name"] == name]
        assert len(data) == n
        cats = Counter(r["cat"] for r in data)
        if name == "beam":
            assert len(cats) == 10 and set(cats.values()) == {40}
        else:
            assert cats == {"1": 282, "2": 321, "3": 96, "4": 841}
        result = out[name] = {}
        for cat in ["all", *sorted(cats)]:
            subset = [r for r in data if cat == "all" or r["cat"] == cat]
            result[cat] = {
                "n": len(subset),
                **{
                    m: round(100 * fmean(points(r, m) for r in subset), 5)
                    for m in MODES
                },
            }
        result["pairs"] = {
            a + "_" + c: paired(data, a, c)
            for a, c in (
                ("graph", "default"),
                ("default", "enhanced"),
                ("default", "rc"),
                ("graph", "rc"),
            )
        }
    return out


if __name__ == "__main__":
    file = OUT / "labels.jsonl"
    if "--export" in sys.argv:
        rows, usage = export()
        scores = summary(rows)
        OUT.mkdir(parents=True, exist_ok=True)
        file.write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf8", newline="\n"
        )
        for name, obj in (("summary", scores), ("usage", usage)):
            (OUT / (name + ".json")).write_text(
                json.dumps(obj, indent=2) + "\n", encoding="utf8", newline="\n"
            )
    scores = summary([json.loads(line) for line in file.read_text("utf8").splitlines()])
    assert scores == b.hp.load(OUT / "summary.json")
    print(json.dumps(scores, indent=2))
