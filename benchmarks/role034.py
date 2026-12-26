"""Classify the proposed passage without seeing the answer or task identity."""

import re

from .trials031 import terms


def classify(question, seen, addition):
    generic = {
        "conversation",
        "back",
        "looking",
        "wondering",
        "earlier",
        "previous",
        "currently",
        "based",
        "considering",
        "between",
        "when",
        "different",
        "mention",
        "about",
        "trying",
        "help",
        "need",
        "affect",
        "impact",
        "combined",
        "improve",
        "understand",
    }
    q = terms(question) - generic
    known = terms(seen)
    count = bool(re.search(r"\b(how many|total|count)\b", question, re.IGNORECASE))
    temporal = bool(
        re.search(r"\b(days?|weeks?|months?|years?)\b", question, re.IGNORECASE)
    )
    nums = set(re.findall(r"\b\d+%?", question))
    result = "noise"
    for clause in re.split(r"[!?;\n]|\.(?:\s|$)", addition):
        match = terms(clause) & q
        if len(match) < 2 or not match & known:
            continue
        if nums and not nums.intersection(re.findall(r"\b\d+%?", clause)):
            continue
        if temporal and not re.search(
            r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\s+\d+|\d+[/:-]\d+|\b(?:today|tomorrow|yesterday|last|next)\b",
            clause,
            re.IGNORECASE,
        ):
            continue
        linked = any(
            a in match and b in match
            for a, b in zip(
                re.findall("[a-z]{4,}", question.lower()),
                re.findall("[a-z]{4,}", question.lower())[1:],
            )
        )
        if not linked and len(match) < 3:
            continue
        if len(match) * 4 < len(q):
            continue
        if re.search(
            r"\b(?:did not|never|not yet|didn't|cancelled|canceled|instead of|planned|scheduled|pending|postponed|abandoned|rejected|excluded|skipped|failed)\b",
            clause,
            re.IGNORECASE,
        ):
            return "exclude"
        if (
            count
            and not temporal
            and not re.search(
                r"\d|\b(?:finished|completed|made|bought|attended|visited|submitted|sent|delivered|paid)\b",
                clause,
                re.IGNORECASE,
            )
        ):
            continue
        if temporal or match - known or re.search(r"\d", clause):
            result = "support"
    return result
