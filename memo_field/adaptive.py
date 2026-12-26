"""Task-conditioned ranking. Only explicit paired interventions supply rewards."""

import hashlib
import math
import re
from dataclasses import dataclass
from datetime import date

from . import ars, liteftp


def classify(q):
    if liteftp.advice(q):
        return "preference"
    if re.search(
        r"\b(when|date|how many (?:days|weeks|months|years|hours)|before|after|ago|earlier|later|since|how (?:old|long)|(?:days?|weeks?|months?|years?|hours?) (?:did|between|until|have|do)|what (?:year|month|day)|first or)\b|哪天|多久|之前|之后|几天",
        q,
        re.IGNORECASE,
    ):
        return "time"
    if ars.many.search(q) or re.search(
        r"\b(?:in total|across|combined|altogether)\b|总共|合计|列出", q, re.IGNORECASE
    ):
        return "multi"
    return "other"


@dataclass(frozen=True)
class Observation:
    task: str
    day: date
    delta: int

    def __post_init__(self):
        if (
            type(self.day) is not date
            or type(self.delta) is not int
            or self.delta not in (-1, 0, 1)
            or self.task not in ("time", "multi", "preference")
        ):
            raise ValueError("invalid paired observation")


def bounds(p, n):
    z = 1.645
    center = p + z * z / (2 * n)
    radius = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return (center - radius) / (1 + z * z / n), (center + radius) / (1 + z * z / n)


@dataclass(frozen=True)
class RankPolicy:
    observations: tuple
    as_of: date
    explore: float = 0.05
    half_life: float = 90
    seed: str = "memo029"
    warmup_days: int = 7

    def __post_init__(self):
        if (
            type(self.as_of) is not date
            or not isinstance(self.observations, tuple)
            or not all(isinstance(x, Observation) for x in self.observations)
        ):
            raise ValueError("expected a frozen tuple of dated observations")
        if type(self.warmup_days) is not int or self.warmup_days < 0:
            raise ValueError("invalid warmup")
        if (
            not 0 <= self.explore <= 1
            or not math.isfinite(self.half_life)
            or self.half_life <= 0
        ):
            raise ValueError("invalid exploration or decay")

    def feedback(self, task):
        pairs = [
            (2 ** (-((self.as_of - r.day).days / self.half_life)), r.delta)
            for r in self.observations
            if r.task == task and r.day <= self.as_of
        ]
        mass = sum(w for w, _ in pairs)
        if mass < 1e-10:
            return 0, 0, (-1, 1)
        pos, neg = [sum(w for w, d in pairs if d == sign) / mass for sign in (1, -1)]
        a, b = bounds(pos, mass)
        c, d = bounds(neg, mass)
        return mass, pos - neg, (a - d, b - c)

    def propose(self, q, order, graph, dense, history, depth, *, cold=frozenset()):
        task = classify(q)
        n, mean, (low, high) = self.feedback(task)
        out = list(order)
        size = min(depth, len(out))
        info = {
            "task": task,
            "mass": n,
            "gain": mean,
            "interval": [low, high],
            "action": "keep",
            "probability": 1.0,
        }
        # No reward for a new record is inferred from an impression or lack of one.
        if n < 5 or size < 5 or len(out) <= size:
            info["action"] = "cold"
            return out, size, info
        tail = [j for j in range(size, min(size + 4, len(out))) if out[j] not in cold]
        if not tail or out[size - 1] in cold:
            info["action"] = "cold"
            return out, size, info
        draw = hashlib.sha256((self.seed + "\0" + q).encode()).digest()
        explore = int.from_bytes(draw[:8], "big") / 2**64 < self.explore
        unique = set(dense) - set(graph)
        pick = None
        if task in ("multi", "time") and low > 0:
            pick = next(
                (
                    j
                    for j in tail
                    if out[j] in unique and history[out[j]]["text"].startswith("user:")
                ),
                None,
            )
        trim = task == "preference" and n >= 18 and high < 0.20
        if explore:
            j = tail[int.from_bytes(draw[8:16], "big") % len(tail)]
            info.update(
                action="explore",
                probability=self.explore / len(tail)
                + (1 - self.explore if j == pick else 0),
            )
            out[size - 1], out[j] = out[j], out[size - 1]
        elif pick is not None:
            info.update(
                action="protect",
                probability=1 - self.explore + self.explore / len(tail),
            )
            out[size - 1], out[pick] = out[pick], out[size - 1]
        else:
            info["probability"] = 1 - self.explore
            if trim:
                # Keep the first three results and all user turns in the initial window.
                start = max(
                    [3] + [i + 1 for i, k in enumerate(out[:size]) if k in cold]
                )
                omit = [
                    k
                    for k in reversed(out[start:size])
                    if history[k]["text"].startswith("assistant:")
                ][:2]
                if omit:
                    out[:size] = [k for k in out[:size] if k not in omit] + omit[::-1]
                    size -= len(omit)
                    info["action"] = "trim"
        return out, size, info
