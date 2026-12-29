"""Recompute paired metrics from sanitized audit labels and frozen v1.0 scores."""

import json
import sys
from pathlib import Path

from .dual101 import ROOT, SECOND, b, frozen
from .score_five100 import COUNTS, OUT, p95

DEST = Path(__file__).parent / "results" / "consistency101"
load = b.hp.load


def export():
    rows = frozen()
    for x in b.hp.load(b.ROOT / "jobs.json"):
        uid = b.ident(x)
        file = uid + ".json"
        row = rows[uid]
        flip = (
            x["name"] == "beam" and row["default"]["correct"] != row["graph"]["correct"]
        )
        graph, base = load(ROOT / "second" / file)
        result = {"uid": uid, "second_graph": graph, "second_default": base}
        online = ROOT / "online" / file
        result["ms"] = load(online)["ms"] if online.exists() else None
        for group in ["123", "3"] if flip else ["3"]:
            for level in group:
                grades = load(ROOT / ("grade" + level) / file)
                v = load(ROOT / level / file)
                calls = [n for k, n in v["calls"] if k == b.closerouter.PATH]
                result[group + "_" + level] = {
                    "action": v.get("audit", "error"),
                    "extra": sum(calls) - row["default"]["reader"],
                    "calls": len(calls) - row["default"]["calls"],
                    "primary": grades[b.closerouter.JUDGE][0],
                    "second": grades[SECOND][0],
                }
        if flip:
            result["grouped"] = load(ROOT / "grade123" / file)
        yield result


def summarize(data):
    rows = frozen()
    old = load(OUT / "summary.json")
    assert len(data) == len(rows) == 2980 and {v["uid"] for v in data} == rows.keys()
    results = {}
    for name in [*COUNTS, "all", "flips"]:
        pairs = [
            (v, rows[v["uid"]])
            for v in data
            if name == "all"
            or rows[v["uid"]]["name"] == name
            or (name == "flips" and "123_3" in v)
        ]
        flips = name == "flips"
        assert len(pairs) == (84 if flips else old[name]["n"])
        stats = results[name] = {"n": len(pairs)}
        for level in ["123_1", "123_2", "123_3"] if flips else ["3_3"]:
            extra = sum(v[level]["extra"] for v, _ in pairs)
            s = stats[level] = {
                "extra_tokens": extra,
                "extra_calls": sum(v[level]["calls"] for v, _ in pairs),
                "changed": sum(v[level]["primary"] is not None for v, _ in pairs),
            }
            if not flips:
                ms = [v["ms"] for v, r in pairs if v["ms"] is not None]
                assert len(ms) == old[name]["default"]["online_n"]
                assert all(
                    (v["ms"] is None) == (r["default"]["online"] is None)
                    for v, r in pairs
                )
                s.update(
                    tokens=old[name]["default"]["tokens"] + extra,
                    p95_ms=round(p95(ms), 3),
                )
            for judge in ("primary", "second"):
                counts = {
                    "graph": 0,
                    "default": 0,
                    "correct": 0,
                    "gain": 0,
                    "loss": 0,
                    "refused": 0,
                    "base_refused": 0,
                    "absent_wrong": 0,
                }
                for v, r in pairs:
                    d = r["default"]
                    a, f = (
                        (d["correct"], d["refused"])
                        if judge == "primary"
                        else v["second_default"]
                    )
                    c, g = v[level][judge] or (a, f)
                    counts["graph"] += (
                        r["graph"]["correct"]
                        if judge == "primary"
                        else v["second_graph"][0]
                    )
                    counts["default"] += a
                    counts["correct"] += c
                    counts["gain"] += c > a
                    counts["loss"] += c < a
                    counts["refused"] += g
                    counts["base_refused"] += f
                    counts["absent_wrong"] += r["absent"] and not c
                s[judge] = counts
        stats["disagreements"] = sum(
            (v[level]["primary"] or [r["default"]["correct"]])[0]
            != (v[level]["second"] or v["second_default"])[0]
            for v, r in pairs
        )
    return results


if __name__ == "__main__":
    source = DEST / "labels.jsonl"
    if "--export" in sys.argv:
        data = list(export())
        results = summarize(data)
        DEST.mkdir(exist_ok=True, parents=True)
        source.write_text(
            "".join(json.dumps(v) + "\n" for v in data), encoding="utf8", newline="\n"
        )
        (DEST / "summary.json").write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf8", newline="\n"
        )
    results = summarize(
        [json.loads(line) for line in source.read_text("utf8").splitlines()]
    )
    assert results == load(DEST / "summary.json")
    print(json.dumps(results, indent=2))
