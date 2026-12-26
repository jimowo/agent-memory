"""Query-time directed walks over visible, affirmative facts."""

import re
from collections import defaultdict
from unicodedata import normalize
from .graph import extract

VERBS = {
    "depends on": "dependency",
    "依赖": "dependency",
    "owned by": "owner",
    "由": "owner",
    "负责": "maintains",
    "runs on": "deployment",
    "maintains": "maintains",
    "belongs to": "membership",
    "属于": "membership",
}


def relation(body):
    text = normalize("NFKC", body).strip().rstrip("。.")
    if len(text) > 256 or "\n" in text:
        return None
    text = re.sub(r"\s*(依赖|由|负责|部署在|使用|位于|属于|的版本是)\s*", r"\1", text)
    if re.search(
        r"[?！!;\n]|未|无|不|没有|可能|如果|\b(not|never|might|maybe|if)\b", text, re.I
    ):
        return None
    for verb, label in VERBS.items():
        sep = r"\s+" + verb + r"\s+" if verb.isascii() else verb
        tail = "负责" if verb == "由" else ""
        match = re.fullmatch(
            r"([\w.-]{1,64})" + sep + r"([\w.-]{1,64})" + tail, text, re.I
        )
        if match:
            return match[1].casefold(), label, match[2].casefold()
    try:
        subject, label, value = extract(text)
    except ValueError:
        return None
    if re.fullmatch(r"[\w.-]{1,64}", value):
        return subject, label, value.casefold()
    return None


def walk(seed, edges, steps, alpha=0.75):
    mass = seed.copy()
    for _ in range(steps):
        nxt = defaultdict(float)
        restart = 1 - alpha
        for src, v in mass.items():
            targets = edges.get(src, {})
            total = sum(targets.values())
            if not total:
                restart += v * alpha
                continue
            for dst, w in targets.items():
                nxt[dst] += alpha * v * w / total
        for node, v in seed.items():
            nxt[node] += restart * v
        delta = sum(abs(nxt.get(k, 0) - mass.get(k, 0)) for k in set(nxt) | set(mass))
        mass = dict(nxt)
        if delta < 1e-9:
            break
    return mass


def rank(field, hits, query, at, kind, mode):
    q = normalize("NFKC", query).casefold()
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
    facts = {}
    subjects = defaultdict(list)
    for row in rows:
        fact = relation(row["body"])
        if fact:
            facts[row["id"]] = fact
            subjects[fact[0]].append(row["id"])
    roots = [
        i
        for s, ids in subjects.items()
        if re.search(r"(?<![a-z0-9_.-])" + re.escape(s) + r"(?![a-z0-9_.-])", q)
        for i in ids
    ]
    if not roots:
        return hits
    wanted = set()
    for pattern, label in [
        ("负责|owner|who", "owner"),
        ("部署|runs on|deploy", "deployment"),
        ("版本|version", "version"),
        ("位于|where", "location"),
        ("依赖|depend", "dependency"),
    ]:
        if re.search(pattern, q):
            wanted.add(label)
    edges = {}
    for i, (_, _, value) in facts.items():
        targets = subjects.get(value, [])
        if len(targets) <= 8:
            edges[i] = {j: 3 if facts[j][1] in wanted else 1 for j in targets if j != i}
    if not any(edges.get(i) for i in roots):
        return hits
    weights = {i: 3 if facts[i][1] in wanted else 1 for i in roots}
    total = sum(weights.values())
    scores = walk(
        {i: w / total for i, w in weights.items()}, edges, 2 if mode == "typed" else 80
    )
    by_id = {r["id"]: r for r in rows}
    ordered = []
    for mid in sorted(scores, key=lambda k: (-scores[k], k)):
        if scores[mid] > 0:
            ordered.append(
                dict(by_id[mid], score=scores[mid], via=[mode, facts[mid][1]])
            )
    ordered.extend(
        dict(r, score=-float(n))
        for n, r in enumerate(hits, 1)
        if scores.get(r["id"], 0) <= 0
    )
    return ordered
