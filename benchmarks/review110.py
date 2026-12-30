"""Read-only per-question dual review of the post-v1.0.1 routing results.

This module only reads the public, de-identified artifacts produced by
``benchmarks.route101``: the per-question scores/costs from ``load()`` and the
saved route decisions in ``benchmarks/results/route101/routes.jsonl``.  It
reads frozen numeric labels only, without raw text, new reader or judge calls.

The two sides are joined strictly by question ``id``.  Both sides must contain
unique ids and the exact same id set; rows are never paired by file order.
For every question the review preserves the five raw route scores, the
original per-row tie handling from ``best([row])`` (highest score first, then
lowest cumulative cost; remaining ties resolved by ``MODES`` order), the
baseline for the benchmark (BEAM ``graph``, LoCoMo ``default``), the
best single-row route, the tied top routes, the potential gain over the
baseline, the routes strictly below the baseline, and the saved cascade and
conservative (``safe``) choices with their deltas against the baseline.

Partial credit is preserved as-is: BEAM event-ordering scores are normalized
Kendall values and other BEAM items may score 0.5, so gains and deltas are
unrounded floats rather than binary indicators.  For the same reason the
cascade/safe/gain values keep the raw score differences with the original
unrounded ``< 0`` comparison used by ``route101.metric``; the frozen six-digit
``delta`` values in ``routes.jsonl`` are only a rounded display, so validation
compares them at six decimals while the output keeps raw differences.  Scores
and stored deltas must all be finite numbers.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

from .inputs110 import SUITES, check, indexed
from .route101 import MODES, best, load

ROUTES = Path(__file__).parent / "results" / "route101" / "routes.jsonl"
BASELINES = {"beam": "graph", "locomo": "default"}
STRATEGIES = (
    "oracle",
    "type_oracle",
    "type_cv",
    "text",
    "domain",
    "safe",
    "budget",
    "cascade",
)
REQUIRED = (
    "id",
    "ref",
    "best",
    "ties",
    "scores",
    "gain",
    "losers",
    "cascade",
    "cascade_delta",
    "safe",
    "safe_delta",
    "cat",
)


def load_routes(path=ROUTES):
    """Parse the saved per-question route decisions as a list of dicts."""
    text = Path(path).read_text("utf8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def numeric(value, field):
    check(
        type(value) in (int, float) and math.isfinite(value),
        f"{field}: expected a finite number",
    )
    return float(value)


def join_by_id(data, routes):
    """Join both sides strictly by id; reject missing, extra, or duplicate ids."""
    left = indexed(data, "data")
    right = indexed(routes, "routes")
    missing = sorted(set(left) - set(right))
    extra = sorted(set(right) - set(left))
    if missing or extra:
        raise ValueError(
            "id mismatch: "
            f"missing from routes={missing[:5]} ({len(missing)}); "
            f"extra in routes={extra[:5]} ({len(extra)})"
        )
    return left, right


def build_row(item, route):
    """Build and validate one review row from a data row and its route row."""
    name = item.get("name")
    if not item.get("id") or route.get("id") != item["id"]:
        raise ValueError("mismatched question IDs")
    if name not in BASELINES:
        raise ValueError(f"{item.get('id')}: unknown benchmark {name!r}")
    ref = BASELINES[name]
    if route.get("ref") != ref:
        raise ValueError(f"{item['id']}: route ref {route.get('ref')!r} != {ref!r}")
    if "cat" not in route or route["cat"] != item.get("cat"):
        raise ValueError(f"{item['id']}: category mismatch")

    scores = item.get("scores")
    if not isinstance(scores, dict) or set(scores) != set(MODES):
        raise ValueError(f"{item['id']}: scores must cover exactly {MODES}")
    raw = {}
    for mode in MODES:
        value = numeric(scores[mode], f"{item['id']} score for {mode}")
        if not 0 <= value <= 1:
            raise ValueError(f"{item['id']}: score outside [0,1]")
        cost = item.get("cost", {}).get(mode)
        if type(cost) not in (float, int) or not math.isfinite(cost) or cost < 0:
            raise ValueError(f"{item['id']}: invalid route cost")
        raw[mode] = float(value)

    picks = route.get("picks")
    stored = route.get("delta")
    check(
        isinstance(picks, dict) and isinstance(stored, dict),
        f"{item['id']}: missing picks or delta",
    )
    missing = [key for key in STRATEGIES if key not in picks or key not in stored]
    if missing:
        raise ValueError(f"{item['id']}: missing strategies {missing}")

    base = raw[ref]
    top = max(raw[mode] for mode in MODES)
    ties = [mode for mode in MODES if raw[mode] == top]
    winner = best([item])
    if winner not in ties:
        raise ValueError(f"{item['id']}: best {winner!r} not among top scores")
    if picks["oracle"] != winner:
        raise ValueError(
            f"{item['id']}: oracle pick {picks['oracle']!r} != best {winner!r}"
        )

    # Output keeps raw unrounded differences to match route101.metric's strict
    # comparison; the frozen stored delta is a rounded display value and is
    # validated at six decimals.  Non-finite stored values are rejected
    # explicitly (NaN comparisons would otherwise pass silently).
    computed = {}
    for key in STRATEGIES:
        mode = picks[key]
        if not isinstance(mode, str) or mode not in raw:
            raise ValueError(f"{item['id']}: unknown route {mode!r} for {key}")
        value = numeric(stored[key], f"{item['id']} delta for {key}")
        raw_delta = raw[mode] - base
        expected = round(raw_delta, 6)
        if expected != float(value):
            raise ValueError(f"{item['id']}: {key} delta {value!r} != {expected}")
        computed[key] = raw_delta

    return {
        "id": item["id"],
        "name": name,
        "cat": item.get("cat"),
        "ref": ref,
        "best": winner,
        "ties": ties,
        "scores": {mode: raw[mode] for mode in MODES},
        "gain": top - base,
        "losers": [mode for mode in MODES if raw[mode] < base],
        "cascade": picks["cascade"],
        "cascade_delta": computed["cascade"],
        "safe": picks["safe"],
        "safe_delta": computed["safe"],
    }


def review_rows(data=None, routes=None):
    """Return 1,940 per-question review rows sorted by id."""
    if data is None:
        data = load()
    if routes is None:
        routes = load_routes()
    left, right = join_by_id(data, routes)
    if Counter(r.get("name") for r in left.values()) != SUITES:
        raise ValueError("incomplete paired suites")
    rows = [build_row(left[uid], right[uid]) for uid in sorted(left)]
    for row in rows:
        missing = [key for key in REQUIRED if key not in row]
        if missing:
            raise ValueError(f"{row.get('id')}: missing fields {missing}")
    return rows
