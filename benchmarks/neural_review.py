"""Audit baseline regression and probe new retrieval on failures with missing evidence."""

import argparse
import json
from pathlib import Path

from .fusion_audit import CACHE, chunks, gold
from .fusion_compare import read


def regression(base, candidate):
    xs = json.loads((CACHE / "lme_s.json").read_bytes())
    ids = {x["question_id"] for x in xs}
    if len(xs) != 500 or len(ids) != 500:
        raise ValueError("invalid corpus")
    a, b = read(base, ids), read(candidate, ids)
    report = {
        "baseline": sum(r["score"] for r in a.values()),
        "candidate": sum(r["score"] for r in b.values()),
        "negative_errors": sum(
            1 - r["score"] for i, r in b.items() if i.endswith("_abs")
        ),
        "changes": {
            k: sum(a[i][k] != b[i][k] for i in ids)
            for k in ("score", "answer", "ranking", "refused")
        },
        "gained": [i for i in sorted(ids) if b[i]["score"] > a[i]["score"]],
        "lost": [i for i in sorted(ids) if b[i]["score"] < a[i]["score"]],
        "errors": {},
    }
    for x in xs:
        i = x["question_id"]
        if a[i]["score"]:
            continue
        g = gold(x)
        r = a[i]
        report["errors"][i] = {
            key: len(g - set(r[key])) for key in ("graph", "dense", "pool", "initial")
        }
        report["errors"][i]["union"] = len(g - set(r["graph"] + r["dense"]))
    return report


def probe(base, root, model):
    from memo_field.neural import Encoder, NeuralIndex

    xs = json.loads((CACHE / "lme_s.json").read_bytes())
    rows = read(base, {x["question_id"] for x in xs})
    enc = Encoder(root / model, model)
    report = {}
    for x in xs:
        i = x["question_id"]
        r = rows[i]
        if r["score"]:
            continue
        g = gold(x)
        if g <= set(r["pool"]):
            continue
        history = {
            f"D{n}:{j}": text
            for n, session in enumerate(x["haystack_sessions"])
            for j, text in enumerate(chunks(session))
        }
        keys = list(history)
        if len(keys) != r["turns"]:
            raise ValueError("inconsistent turns")
        idx = NeuralIndex(enc, [v[:384] for v in history.values()])
        q = enc.encode(x["question"])
        report[i] = {}
        for mode in (
            ["sparse"] if model == "splade" else ["dense", "sparse", "hybrid", "multi"]
        ):
            order = [keys[j] for j in idx.rank(q, mode)]
            report[i][mode] = {
                "gold": len(g),
                "missing50": len(g - set(order)),
                "missing_initial": len(g - set(order[: len(r["initial"])])),
                "rescued": len((g - set(r["pool"])) & set(order)),
            }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("path", type=Path)
    parser.add_argument("--model", choices=["splade", "bge"])
    args = parser.parse_args()
    print(
        json.dumps(
            probe(args.base, args.path, args.model)
            if args.model
            else regression(args.base, args.path),
            indent=2,
        )
    )
