"""Candidate coverage from cached public API traces, independent of answer generation."""

import json
import sys
from collections import Counter
from pathlib import Path

from memo_field.fusion import dense_weight, fuse

from .lme_vectors import CACHE, chunks


def gold(x):
    result = set()
    for n, session in enumerate(x["haystack_sessions"]):
        j = 0
        for turn in session:
            if turn.get("has_answer"):
                result.add(f"D{n}:{j}")
            j += len(list(chunks([turn])))
    return result


def audit(path):
    lines = Path(path).read_bytes().splitlines()
    rows = {r["id"]: r for r in map(json.loads, lines)}
    data = json.loads((CACHE / "lme_s.json").read_bytes())
    if (
        len(data) != 500
        or len(lines) != 500
        or len(rows) != 500
        or set(rows) != {x["question_id"] for x in data}
    ):
        raise ValueError("need 500 questions")
    counts = {}
    for x in data:
        i = x["question_id"]
        if i.endswith("_abs"):
            continue
        r = rows[i]
        g = gold(x)
        if not g:
            raise ValueError(i)
        a, b = r["graph"], r["dense"]
        old = g <= set(r["pool"])
        for name, w, p in [
            ("baseline", 1, True),
            ("equal", 1, False),
            ("static", 1.1, False),
            ("protected_static", 1.1, True),
            ("dynamic", dense_weight(x["question"]), False),
            ("protected_dynamic", dense_weight(x["question"]), True),
        ]:
            pool = fuse(a, b, w, p)
            if name == "baseline" and pool != r["pool"]:
                raise ValueError(i)
            ok = g <= set(pool)
            counts.setdefault(name, Counter()).update(
                n=1,
                complete=int(ok),
                gained=int(ok and not old),
                lost=int(old and not ok),
                changed=int(set(pool) != set(r["pool"])),
            )
    return counts


if __name__ == "__main__":
    print(json.dumps(audit(sys.argv[1]), indent=2))
