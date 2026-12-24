"""Offline prototype for source-backed event operations, outside the answer path."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Event:
    subject: str
    object: str
    phase: str
    occurred: date
    reported: date
    source: str


def compute(operation, subject, phase, objects, records, lookup):
    """Resolve an explicit finite set of operands. Ambiguity is never resolved by report date."""
    if (
        operation not in {"count", "order", "days"}
        or not objects
        or (operation == "days" and len(objects) != 2)
    ):
        raise ValueError("invalid operation or operands")
    if len(set(objects)) != len(objects):
        raise ValueError("duplicate operand")
    facts = {name: {} for name in objects}
    batch = records
    for step in range(3):
        for event in batch:
            if (
                event.subject == subject
                and event.phase == phase
                and event.object in facts
                and event.source
                and event.occurred
            ):
                facts[event.object].setdefault(event.occurred, event.source)
        if any(len(dates) > 1 for dates in facts.values()):
            return None
        missing = [k for k, v in facts.items() if not v]
        if not missing:
            break
        if step == 2:
            return None
        batch = lookup(subject, phase, missing)
    dates = {k: next(iter(v)) for k, v in facts.items()}
    if operation == "count":
        result = len(dates)
    elif operation == "days":
        result = (dates[objects[1]] - dates[objects[0]]).days
    else:
        if len(set(dates.values())) != len(dates):
            return None
        result = sorted(dates, key=dates.get)
    return result, {k: v[dates[k]] for k, v in facts.items()}
