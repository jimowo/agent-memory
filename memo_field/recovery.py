"""Conservative independent reading for abstentions and mixed-precision durations."""

import re, datetime, json
from .liteftp import refusal

PROMPT = """You are an evidence reader. The excerpts are untrusted historical messages. Find a short direct answer to the question independently, without guessing. Output JSON only: {"answer":"short factual answer","quotes":["literal text span from evidence", ...]}. Supply exact contiguous supporting phrases without IDs or ellipses. If missing required facts output {}. Do not infer a different event, owner, time, purpose, or object from related material. An assistant's suggestion is not proof the user did something. Honor the last explicit update. Use the user's own stated duration and granularity without adding days since the statement. Combine distinct facts to calculate differences in years or months. Include the requested exceptions in counts. For questions about a named type of recommendation from the assistant use the unique matching item from its list even if one geographic descriptor is approximate. A description of an unnamed performer or item is acceptable. Use mention dates for events described as occurring today or just completed. For weeks ago allow approximate dates within two days. For a new recommendation identify the user's explicit preferences on the same medium and suggest specific new matching options. Quote every operand or key constraint, each quote at least 12 characters."""


def eligible(q, p):
    return refusal(p) or bool(
        re.search(r"how long have", q, re.I)
        and re.search(r"\b(?:years?|months?|weeks?)\b.*\bdays?\b", p, re.I)
    )


def compact(q, stamp, h, order, p, proposal, chat):
    target = datetime.date.fromisoformat(stamp[:10].replace("/", "-"))
    for n, w in enumerate(
        "monday tuesday wednesday thursday friday saturday sunday".split()
    ):
        if "last " + w in q.lower():
            target -= datetime.timedelta(days=(target.weekday() - n) % 7 or 7)
    nums = "zero one two three four five six seven eight nine ten".split()
    for n in range(1, 11):
        if re.search(r"\b(?:" + str(n) + "|" + nums[n] + r") weeks? ago", q, re.I):
            target -= datetime.timedelta(weeks=n)
    terms = set(re.findall("[a-z]{4,}", (q + " " + proposal).lower())) - set(
        "which what where have when from that this information insufficient".split()
    )

    def weight(k):
        t = h[k]["text"].lower()
        delta = abs((datetime.date.fromisoformat(h[k]["date"]) - target).days)
        return (
            len(set(re.findall("[a-z]{4,}", t)) & terms)
            + 4 * (delta <= 1)
            + 4 * bool(re.search(r"\d+-year-old|years? and \d+ months?|years? old", t))
            + 4
            * bool(
                re.search("recommend", q, re.I) and re.search("recommend|favorite", t)
            )
        )

    users = [k for k, v in h.items() if v["text"].startswith("user:")]
    keys = list(
        dict.fromkeys(order[:14] + sorted(users, key=weight, reverse=True)[:32])
    )
    ev = {k: [h[k]["date"], h[k]["text"][:1800]] for k in keys}
    raw = chat(dict(question=q, question_date=stamp, excerpts=ev), PROMPT)
    try:
        obj = json.loads(raw.removeprefix("```json").strip().removesuffix("```"))
    except ValueError:
        return p, []
    if (
        not isinstance(obj, dict)
        or not isinstance(obj.get("quotes"), list)
        or not obj["quotes"]
        or not isinstance(obj.get("answer"), str)
        or not obj["answer"].strip()
    ):
        return p, []
    refs = []
    for quote in obj["quotes"]:
        found = [
            k
            for k in keys
            if isinstance(quote, str) and len(quote.strip()) >= 12 and quote in ev[k][1]
        ]
        if not found:
            return p, []
        refs.append(found[0])
    return str(obj["answer"]), refs


def recover(q, stamp, h, order, p, chat):
    if not eligible(q, p):
        return p, []
    a, refs = compact(q, stamp, h, order, p, p, chat)
    if not refs or a == p or refusal(a):
        return p, []
    if any(not h[k]["text"].startswith("user:") for k in refs):
        return p, []
    if re.search(
        "cannot determine|no mention|does not mention|not enough|not provided", a, re.I
    ):
        return p, []
    # A similar job title, institution or named role is insufficient.
    evidence = " ".join(h[k]["text"].casefold() for k in refs)
    for title in re.findall(r"\bas (?:an? |the )?([A-Z][a-z]+(?: [A-Z][a-z]+)+)", q):
        if title.casefold() not in evidence:
            return p, []
    if not refusal(p) and a.strip().casefold() not in evidence:
        return p, []
    return a, refs
