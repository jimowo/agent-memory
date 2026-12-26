"""Deterministic event frame checks for a single proposed addition."""

import re

from .trials031 import terms


def event_match(question, seen, addition):
    aliases = {
        "finish": "complete finish accomplish",
        "meet": "meet appointment",
        "score": "score accuracy grade",
        "plan": "plan intend",
        "apply": "apply application",
        "improve": "improve improvement",
        "monitor": "monitor track",
        "use": "use utilize",
        "pay": "pay spend cost",
        "buy": "buy purchase",
        "visit": "visit travel",
        "submit": "submit submission",
        "schedule": "schedule deadline",
        "start": "start begin",
        "attend": "attend join",
        "recommend": "recommend suggest",
    }

    def actions(text):
        tokens = re.findall("[a-z]+", text.lower())
        return {
            name
            for name, forms in aliases.items()
            if any(
                token == verb
                or token
                in {
                    verb + "s",
                    verb + "ed",
                    verb + "ing",
                    verb.rstrip("e") + "ing",
                    verb + "d",
                    verb + "ned",
                    verb + "ning",
                }
                for verb in forms.split()
                for token in tokens
            )
        }

    q = terms(question)
    known = terms(seen)
    missing = q - known
    requested = actions(question)
    numbers = set(re.findall(r"\b\d+%?", question))
    temporal = re.search(r"\b(days?|weeks?|months?|years?)\b", question, re.IGNORECASE)
    for clause in re.split(r"[.!?;\n]|\b(?:but|whereas|although)\b", addition):
        overlap = terms(clause) & q
        if not (overlap & missing and overlap & known):
            continue
        if not requested & actions(clause):
            continue
        if re.search(
            r"\b(?:did not|never|not yet|didn't|cancelled|canceled|instead of)\b",
            clause,
            re.IGNORECASE,
        ):
            continue
        if numbers and not numbers.intersection(re.findall(r"\b\d+%?", clause)):
            continue
        if temporal and not re.search(
            r"\b(?:on|at|before|after|until|yesterday|today|tomorrow|last|next)\b|\d+[/:-]\d+",
            clause,
            re.IGNORECASE,
        ):
            continue
        if len(overlap) >= max(2, (len(q) + 2) // 3):
            return True
    return False
