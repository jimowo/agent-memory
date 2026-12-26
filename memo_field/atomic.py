"""Extract source-grounded clauses and promote articles linked by those clauses."""

import re
from collections import Counter, defaultdict
from math import log

from .facts import tokens


def extract(body):
    """Return subject, verbatim clause and its half-open source offsets."""
    prefix = re.match(r"^([^:\n：]{1,160})[:：]\s*", body)
    subject = prefix[1].strip() if prefix else ""
    start = prefix.end() if prefix else 0
    for boundary in re.finditer(r"(?<=[。！？；])|(?<=[.!?;])\s+|\n+|$", body):
        if boundary.start() <= start:
            continue
        text = body[start : boundary.start()].strip()
        if text:
            pos = body.index(text, start)
            yield subject, text, pos, pos + len(text)
        start = boundary.end()


def words(s):
    return " ".join(re.findall(r"\w+", s.casefold()))


def rank(field, hits, query, at, kind, limit):
    rows = field.rows(
        """SELECT id,name,body,kind,source,start,end,session FROM memories
        WHERE owner=? AND space=? AND start<=? AND (end IS NULL OR end>?)
        AND (?='' OR kind=?) ORDER BY id""",
        *field.scope,
        at,
        at,
        kind,
        kind,
    )
    query_terms = tokens(query)
    if not query_terms or not rows:
        return hits
    docs = {r["id"]: r for r in rows}
    spans = {i: list(extract(r["body"])) for i, r in docs.items()}
    titles = {
        i: words(re.sub(r"\s*\([^()]+\)$", "", ss[0][0]))
        for i, ss in spans.items()
        if ss
    }
    counts = Counter(titles.values())
    posting = defaultdict(set)
    for i, title in titles.items():
        if len(title) >= 3 and counts[title] == 1:
            posting[title.split()[0]].add(i)
    freq = Counter(t for r in rows for t in tokens(r["body"]) & query_terms)

    def match(text):
        return sum(
            log((len(rows) + 1) / (freq[t] + 1)) + 0.2
            for t in sorted(tokens(text) & query_terms)
        )

    weights = {}
    q = " " + words(query) + " "
    for i, title in titles.items():
        weights[i] = max(match(s[1]) for s in spans[i]) + match(title)
        if len(title) >= 3 and " " + title + " " in q:
            weights[i] += 5
    anchors = sorted((i for i in weights if weights[i] > 0), key=lambda i: -weights[i])[
        :2
    ]
    if not anchors:
        return hits
    links = {}
    for src in anchors:
        for _, text, lo, hi in spans[src]:
            normal = " " + words(text) + " "
            for token in set(normal.split()):
                for dst in posting.get(token, ()):
                    if dst != src and " " + titles[dst] + " " in normal:
                        value = weights[src] + match(text) + weights[dst]
                        if dst not in links or value > links[dst][0]:
                            links[dst] = (value, src, lo, hi)
    # Keep the Graph order whenever selected evidence already fits the budget.
    chosen = (
        anchors[:1] + sorted(links, key=lambda i: (-links[i][0], i))[:2] + anchors[1:]
    )
    selected = list(dict.fromkeys(chosen))[:limit]
    top = hits[:limit]
    missing = [i for i in selected if i not in {h["id"] for h in top}]
    if not missing:
        return hits
    for i in missing:
        if len(top) == limit:
            index = max(n for n, h in enumerate(top) if h["id"] not in selected)
            top.pop(index)
        row = dict(
            docs[i], score=top[-1]["score"] if top else weights[i], via=["atomic"]
        )
        if i in links:
            _, source, lo, hi = links[i]
            row["bridge"] = {"source_id": source, "start": lo, "end": hi}
        top.append(row)
    return top
