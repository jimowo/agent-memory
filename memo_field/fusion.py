"""Query-aware candidate fusion and bounded removal of redundant excerpts."""

import re
from collections import Counter


def dense_weight(question):
    if re.search(
        r"(?:\b[A-Z]+_\w+|\b\w+\.(?:py|cpp|json|toml)\b|\bv?\d+\.\d+\.\d+\b|0x[0-9a-fA-F]+)",
        question,
    ):
        return 0.85
    if re.search(
        r"\b(?:recommend|suggest|advice|should I|tips)\b|推荐|建议",
        question,
        re.IGNORECASE,
    ):
        return 1.2
    if re.search(
        r"\b(?:how many|how much|total|earliest|order|list|all)\b|多少|总共|顺序",
        question,
        re.IGNORECASE,
    ):
        return 1.15
    return 1.1


def fuse(graph, dense, weight, protect=False):
    scores = Counter()
    for lane, scale in ((graph, 1.0), (dense, weight)):
        for rank, key in enumerate(lane, 1):
            scores[key] += scale / (60 + rank)
    ranked = sorted(scores, key=scores.get, reverse=True)
    if not protect:
        return ranked[:50]
    keep = set(ranked[:30])
    for lane, other, n in ((dense, graph, 14), (graph, dense, 6)):
        keep.update([k for k in lane if k not in other][:n])
    for key in ranked:
        if len(keep) >= 50:
            break
        keep.add(key)
    return [k for k in ranked if k in keep]


def diversify(order, history, depth):
    """Backfill redundant turns with unseen terms from the first 30, preserving rank within groups."""
    if len(order) <= depth:
        return order

    def words(k):
        return set(re.findall(r"\w+", history[k]["text"].casefold()))

    selected = []
    deferred = []
    seen = []
    for k in order[:30]:
        tokens = words(k)
        redundant = any(
            history[k]["date"] == history[prev]["date"]
            and history[k]["text"].partition(":")[0]
            == history[prev]["text"].partition(":")[0]
            and len(tokens & old) >= 0.85 * max(1, len(tokens | old))
            and {w for w in tokens if any(c.isdigit() for c in w)}
            == {w for w in old if any(c.isdigit() for c in w)}
            for prev, old in seen
        )
        if redundant:
            deferred.append(k)
        else:
            selected.append(k)
            seen.append((k, tokens))
        if len(selected) == depth:
            break
    if not deferred or len(selected) < depth:
        return order
    return selected + [k for k in order if k not in selected]
