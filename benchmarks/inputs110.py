"""Verify frozen inputs, reconstruct Graph hits and export ONLY numeric features.

The private cache is optional. No remote reader, vector model, or scorer is run.
The public release is reproducible without the private extraction step.
"""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

from memo_field import Field, terms

# Keep the public table schema available without loading the legacy numerical
# benchmark stack. Recomputations cross-check this order against the frozen one.
MODES = ("classic", "graph", "default", "enhanced", "rc")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "benchmarks/results/evidence110"
SUITES = {"beam": 400, "locomo": 1540}
N_GROUPS = {"beam": 20, "locomo": 10}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    with path.open(encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def indexed(records, label="data"):
    result = {}
    for row in records:
        check(isinstance(row, dict), f"{label}: row is not an object")
        uid = row.get("id")
        check(isinstance(uid, str) and uid, f"{label}: missing or invalid ID")
        check(uid not in result, f"{label}: duplicate ID {uid}")
        result[uid] = row
    return result


def check_freeze(root=ROOT):
    raw = (root / "benchmarks/results/evidence110/freeze.json").read_bytes()
    check(
        hashlib.sha256(raw).hexdigest()
        == "80848c9ac5becc11fdd32f1c307b949c47358746a983dd5b003c4346fc5e5684",
        "frozen manifest changed",
    )
    data = json.loads(raw)
    for path, expected in data["sha256"].items():
        check(
            hashlib.sha256((root / path).read_bytes()).hexdigest() == expected,
            f"changed frozen input: {path}",
        )
    return data


def write_json(path, obj):
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )


def write_rows(path, records):
    with path.open("w", encoding="utf8", newline="\n") as out:
        for row in records:
            out.write(
                json.dumps(
                    row, ensure_ascii=False, separators=(",", ":"), allow_nan=False
                )
                + "\n"
            )


def source_index(docs):
    result = {}
    for key, session, day, body in docs:
        check(key not in result, "ambiguous source ID")
        result[key] = {"text": body.strip(), "session": session, "date": day}
    return result


def long_group(docs):
    # Same 15k chunk boundaries and insertion order as five100.build_db.
    field = Field(":memory:", "eval", "trial", offline=True)
    for i, (src, session, day, text) in enumerate(docs):
        for offset in range(0, len(text), 15000):
            part = text[offset : offset + 15000].strip()
            if part:
                key = f"turnid{i + 1}" + (f"x{offset}" if offset else "")
                field.remember(
                    part, source=src, session=session, key=key, reference_date=day
                )
    return field


def evidence(question, source_ids, by_id, database=None):
    """Disambiguate split sources by rerunning the exact local Graph retrieval."""
    if any(len(by_id[s]["text"]) > 15000 for s in source_ids):
        check(database is not None, "chunked documents require retrieval replay")
        words = terms(question, True)
        query = question if len(words) <= 64 else " ".join(words[:64])
        hits = database.recall(query, mode="graph", limit=10)["hits"]
        check([h["source"] for h in hits] == source_ids, "Graph replay order changed")
        return [dict(by_id[h["source"]], text=h["body"]) for h in hits]
    return [by_id[s] for s in source_ids]


def validate_cached_answer(job, reply, prompt, ids, uid):
    from . import omni101

    # Reference answers occur ONLY in this provenance check. Match all request
    # digests with the original manifest without sending any request.
    actual = []
    for kind, system, user in omni101.requests(job, reply, prompt):
        data = json.dumps([omni101.MODEL, kind, system, user]).encode()
        actual.append(hashlib.sha256(data).hexdigest())
    check(ids == actual, f"cached question/answer mismatch: {uid}")


def private_inputs(cache):
    """Yield query and each observed first route. Never pass the job to a featurizer."""
    from . import omni101

    check(tuple(omni101.MODES) == MODES, "frozen route order changed")
    base = cache / "five100"
    # The frozen loader reads the prompt constants via AST without executing the file.
    from unittest.mock import patch

    with patch.object(omni101, "WORK", cache / "om101"):
        prompt = omni101.prompts()
    manifest = indexed(json.loads((cache / "om101/manifest.json").read_bytes()))
    labels = indexed(rows(OUT.parent / "omni101/labels.jsonl"))
    by_group = defaultdict(list)
    seen = set()
    for job in json.loads((base / "jobs.json").read_bytes()):
        if job["name"] not in SUITES:
            continue
        uid = omni101.b.ident(job)
        check(
            uid not in seen and job["group"] == uid.rsplit("_", 1)[0].replace("_", ""),
            "duplicate or wrong conversation",
        )
        seen.add(uid)
        by_group[job["group"]].append((uid, job))
    check(seen == labels.keys() == manifest.keys(), "cache coverage mismatch")
    check(len(by_group) == sum(N_GROUPS.values()), "wrong conversation count")
    for group, jobs in sorted(by_group.items()):
        docs = json.loads((base / "docs" / (group + ".json")).read_bytes())
        by_id = source_index(docs)
        db = long_group(docs) if any(len(d[3]) > 15000 for d in docs) else None
        try:
            for uid, job in jobs:
                name = job["name"]
                check(
                    name == labels[uid]["name"] == manifest[uid]["name"]
                    and job["cat"] == labels[uid]["cat"] == manifest[uid]["cat"],
                    uid,
                )
                for mode in MODES:
                    # Match all five routes to the frozen answer manifest, even
                    # though no alternate answer is passed to the predictor.
                    path = (
                        base / "rc101/3" / (uid + ".json")
                        if mode == "rc"
                        else base / "paired/results" / (uid + "_" + mode + ".json")
                    )
                    record = json.loads(path.read_bytes())
                    validate_cached_answer(
                        job, record["answer"], prompt, manifest[uid][mode], uid
                    )
                    if mode == "graph" or (mode == "default" and name == "locomo"):
                        check(mode == "graph" or db is None, "ambiguous default hit")
                        docs_in_order = evidence(job["q"], record["sources"], by_id, db)
                        yield uid, mode, job["q"], docs_in_order, record["answer"]
        finally:
            if db is not None:
                db.db.close()


def extract(cache):
    from memo_field.evidence import evidence_features

    table = {}
    columns = None
    counts = defaultdict(int)
    for uid, mode, question, sources, answer in private_inputs(cache.resolve()):
        values = evidence_features(question, sources, answer)
        keys = sorted(values)
        if columns is None:
            columns = keys
        check(
            keys == columns
            and all(x.startswith(("q_", "e_", "a_")) for x in keys)
            and all(math.isfinite(v) for v in values.values()),
            "unstable feature schema",
        )
        row = table.setdefault(uid, {"id": uid})
        check(mode not in row, uid)
        row[mode] = [round(float(values[k]), 8) for k in columns]
        counts[mode] += 1
    check(dict(counts) == {"graph": 1940, "default": 1540}, "incomplete feature rows")
    return {"columns": columns, "counts": dict(counts)}, [
        table[k] for k in sorted(table)
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--cache", type=Path, required=True, help="Original private .cache directory"
    )
    p.add_argument(
        "--export",
        action="store_true",
        help="Write numeric features instead of verifying",
    )
    args = p.parse_args()
    check_freeze()
    meta, records = extract(args.cache)
    if args.export:
        write_json(OUT / "columns.json", meta)
        write_rows(OUT / "features.jsonl", records)
    else:
        check(
            meta == json.loads((OUT / "columns.json").read_bytes())
            and records == list(rows(OUT / "features.jsonl")),
            "feature mismatch",
        )
    print(
        meta["counts"], len(meta["columns"]), "features; 9700 cached responses verified"
    )
