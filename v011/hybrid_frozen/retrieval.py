"""Deterministic query rewriting and weighted reciprocal rank fusion."""
import re
from collections import defaultdict

STOP = set("""a an the to at of by from and or in on for with about as into during
what which where when how why who whom whose did do does had have has was were
is are be been being would could can should will might that this these those if
his her their them him she he they it its s i my me you your please
some any many much all most likely according""".split())
ZH_FILLER = re.compile(r"请问|请帮我|帮我查一下|是什么|有哪些|什么|怎么|如何|哪里|哪个|了吗|的|？")
ALIASES = {
    "went":"go", "gone":"go", "bought":"buy", "gave":"give", "got":"get",
    "took":"take", "saw":"see", "made":"make", "read":"book", "wrote":"write",
    "children":"child kids", "job":"work career", "work":"job", "live":"move home",
    "enjoy":"love like", "favorite":"love like", "hobby":"enjoy love",
    "feel":"felt", "felt":"feel", "plan":"planning want", "receive":"got",
    "显存":"HBM", "部署":"deploy", "时延":"latency", "推理":"inference",
    "并发":"concurrency", "报错":"error", "吞吐":"throughput",
    "go":"went gone", "buy":"bought", "give":"gave given", "get":"got",
    "take":"took taken", "see":"saw seen", "make":"made", "write":"wrote written",
    "eat":"ate eaten", "meet":"met", "find":"found", "run":"ran", "begin":"began",
    "wear":"wore", "win":"won", "lose":"lost", "teach":"taught", "bring":"brought",
    "say":"said", "think":"thought", "send":"sent", "tell":"told",
    "leave":"left", "become":"became", "choose":"chose chosen",
    "learn":"learnt", "sell":"sold", "spend":"spent", "pay":"paid",
    "sing":"sang sung", "draw":"drew drawn", "speak":"spoke spoken",
    "build":"built", "grow":"grew grown", "fly":"flew flown", "drive":"drove driven",
    "hear":"heard", "keep":"kept", "hold":"held", "break":"broke broken",
    "fall":"fell fallen", "ride":"rode ridden", "drink":"drank drunk", "swim":"swam swum",
    "name":"named called", "start":"began", "beginning":"start", "present":"gift",
    "hbm":"显存", "deploy":"部署", "latency":"时延", "inference":"推理",
    "concurrency":"并发", "error":"报错", "throughput":"吞吐",
}


def rewrite(query, original, tokenize):
    clean = ZH_FILLER.sub(" ", query)
    clean = re.sub(r"(?i)^\s*(please\s+)?tell me\b", "", clean)
    words = tokenize(clean, True)
    focus = [w for w in words if w not in STOP] or original
    extra = [v for w in focus for v in ALIASES.get(w, "").lower().split()]
    if not extra and not any(re.fullmatch("[a-z]{3,}",w) for w in focus):
        return focus, []
    return focus, list(dict.fromkeys(focus + extra))[:96]


def fuse(exact, stem, focus, adjacent):
    rows, scores = {}, defaultdict(float)
    for candidates, weight in ((exact,1.0),(stem,2.5)):
        for rank, row in enumerate(candidates,1):
            mid = row["id"]
            rows[mid] = row
            scores[mid] += weight/(2+rank)

    targets = set(focus)
    def speaker(row):
        prefix, sep, _ = row["body"].replace("：",":",1).partition(":")
        return bool(sep and row["session"] and prefix.casefold().strip() in targets)

    # Only the top direct matches can expand. Never recursively walk a session.
    context = defaultdict(float)
    for mid in sorted(scores,key=scores.get,reverse=True)[:10]:
        row = rows[mid]
        if not row["session"]:
            continue
        for other in adjacent(row):
            oid = other["id"]
            rows.setdefault(oid,other)
            reply = oid > mid and any(q in row["body"] for q in ("?", "？"))
            weight = 0.86 if reply else 0.30
            context[oid] = max(context[oid],scores[mid]*weight)
    for mid,row in rows.items():
        score = scores[mid] + context[mid]
        if speaker(row):
            score *= 2.5
        if row["session"] and row["body"].rstrip().endswith(("?", "？")):
            score *= 0.72
        row["score"] = score
    return sorted(rows.values(), key=lambda r:(r["score"],r["id"]),reverse=True)
