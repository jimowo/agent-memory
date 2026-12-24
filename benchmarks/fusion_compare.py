"""Score evidence selection and paired answer flips from two complete LME-S runs."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from memo_field.fusion import diversify
from memo_field.graph import event_day

from .fusion_audit import gold
from .lme_vectors import CACHE, chunks


def coverage_order(question, order, history, depth):
    """Greedy proxy for fact coverage. Reward new query terms and retain rank as prior."""
    query = set(re.findall(r"\w{4,}", question.casefold()))
    remaining = order[:30]
    features = {
        k: query.intersection(re.findall(r"\w+", history[k]["text"].casefold()))
        for k in remaining
    }
    rank = {k: i for i, k in enumerate(remaining)}
    result = []
    while remaining and len(result) < depth:
        key = max(
            remaining, key=lambda k: 1 / (1 + rank[k]) + 0.1 * len(features[k] & query)
        )
        result.append(key)
        remaining.remove(key)
        query -= features[key]
    return result


def evidence(x, r):
    h = {
        f"D{n}:{j}": {"date": event_day(stamp, None), "text": text}
        for n, (session, stamp) in enumerate(
            zip(x["haystack_sessions"], x["haystack_dates"], strict=True)
        )
        for j, text in enumerate(chunks(session))
    }
    ranked = r["reranked"]
    depth = len(r["initial"])
    diverse = diversify(ranked, h, depth)[:depth]
    if diverse != r["initial"] or sorted(ranked) != sorted(r["pool"]):
        raise ValueError("expected diversified run with full reranker trace")
    return {
        "relevance": ranked[:depth],
        "diverse": diverse,
        "coverage": coverage_order(x["question"], ranked, h, depth),
    }


def read(path, ids):
    rows = list(map(json.loads, Path(path).read_bytes().splitlines()))
    if (
        len(rows) != 500
        or {r["id"] for r in rows} != ids
        or any(r.get("score") not in (0, 1) or "error" in r for r in rows)
    ):
        raise ValueError("need 500 distinct scored questions without errors")
    return {r["id"]: r for r in rows}


def compare(base, candidate, static=None):
    xs = json.loads((CACHE / "lme_s.json").read_bytes())
    ids = {x["question_id"] for x in xs}
    if len(ids) != 500 or len(xs) != 500:
        raise ValueError("invalid corpus")
    old, new = read(base, ids), read(candidate, ids)
    plain = read(static, ids) if static else None
    summary = {}
    for x in xs:
        i = x["question_id"]
        a, b = old[i], new[i]
        negative = i.endswith("_abs")
        measures = {
            "total": 1,
            "base": a["score"],
            "candidate": b["score"],
            "gained": int(b["score"] > a["score"]),
            "lost": int(b["score"] < a["score"]),
            "base_refusal": int(a["refused"]),
            "candidate_refusal": int(b["refused"]),
        }
        if plain:
            c = plain[i]
            if c["pool"] != b["pool"] or c["ranking"] != b["reranked"]:
                raise ValueError("mismatched candidate pool or reranker")
            measures.update(
                static=c["score"],
                static_gained=int(c["score"] > a["score"]),
                static_lost=int(c["score"] < a["score"]),
                static_refusal=int(c["refused"]),
                diverse_gained=int(b["score"] > c["score"]),
                diverse_lost=int(b["score"] < c["score"]),
            )
        if not negative:
            g = gold(x)
            if not g:
                raise ValueError(i)
            stages = {
                "base_pool": a["pool"],
                "pool": b["pool"],
                "base_initial": a["initial"],
                **evidence(x, b),
            }
            measures.update({k: int(g <= set(v)) for k, v in stages.items()})
            measures["diverse_changed"] = int(stages["diverse"] != stages["relevance"])
        for group in ("all", "negative" if negative else x["question_type"]):
            summary.setdefault(group, Counter()).update(measures)
    return summary


if __name__ == "__main__":
    print(json.dumps(compare(*sys.argv[1:]), indent=2))
