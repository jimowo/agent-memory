"""Look for opposing first-person statements on the same topic."""

import re

from .trials031 import terms


def reconcile(q, h, refs, expand):
    base = {k: [h[k]["date"], h[k]["text"][:1200]] for k in refs}
    if not re.search(
        r"^(?:have|had|did|do|am|was|has|is|were|are|can)\s+(?:I|my|we)\b",
        q,
        re.IGNORECASE,
    ):
        return base
    stop = {
        "ever",
        "before",
        "worked",
        "usually",
        "been",
        "have",
        "used",
        "this",
        "project",
        "about",
        "what",
        "after",
        "with",
        "from",
        "that",
        "there",
        "when",
        "during",
        "really",
        "never",
        "also",
        "some",
        "other",
        "just",
        "would",
        "could",
    }

    def topics(t):
        return {w.rstrip("s") for w in terms(t) - stop}

    wanted = topics(q)
    if not wanted:
        return base
    sides = [[], []]
    for k in h if expand else refs:
        text = h[k]["text"][:1200]
        if not text.startswith("user:"):
            continue
        for clause in re.split(r"[.!?;\n]|\b(?:but|although|however)\b", text):
            match = topics(clause) & wanted
            if not match or not re.search(
                r"\b(?:I|we|my|our)\b", clause, re.IGNORECASE
            ):
                continue
            neg = bool(
                re.search(
                    r"\b(?:never|haven't|hadn't|didn't|don't|not once|no longer|not yet|not ever|have not|did not)\b",
                    clause,
                    re.IGNORECASE,
                )
            )
            if not neg and not re.search(
                r"\b(?:I|we)(?:'ve| have| was| am|'m| [a-z]+ed| met| got| read| did| made| took| use| feel| had| went| saw| bought| wrote| started| work| spent)\b",
                clause,
                re.IGNORECASE,
            ):
                continue
            sides[int(neg)].append((k, match))
    candidates = []
    for a, ma in sides[0]:
        for b, mb in sides[1]:
            if ma & mb and len(ma | mb) >= min(len(wanted), 2):
                candidates.append(
                    (len(ma & mb), len(ma | mb), int(a in base) + int(b in base), a, b)
                )
    if not candidates:
        return base
    *_, a, b = max(candidates)
    # Metadata only. No instructions, answer hints, or generated quotations.
    result = {}
    for k in dict.fromkeys((a, b)):
        label = "both" if a == b else ("affirmation" if k == a else "denial")
        result[f"{k} [potential conflict; {label}; unresolved]"] = [
            h[k]["date"],
            h[k]["text"][:1200],
        ]
    result.update({k: v for k, v in base.items() if k not in (a, b)})
    return result
