"""Bounded offline RSI pilot. No provider, shell, Git or deployment hooks."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICY = HERE / "rsi_policy.json"
OUTPUT = HERE.parent / ".cache" / "rsi"
METRICS = ("semantic", "checked", "em", "all", "length")


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def read_inputs(policy):
    folder = HERE / "results" / policy["input"]
    raw = (folder / "qa.jsonl").read_bytes().replace(b"\r\n", b"\n")
    if fingerprint(raw) != policy["sha256_lf"]:
        raise ValueError("frozen results changed")
    rows = [json.loads(line) for line in raw.splitlines()]
    ids = json.loads((folder / "freeze.json").read_text(encoding="utf8"))["ids"]
    if not ids or len(ids) != len(set(ids)) or ids != [r["id"] for r in rows]:
        raise ValueError("sample IDs missing, repeated or reordered")
    for r in rows:
        for m in (policy["baseline"], policy["alternative"]):
            t = r[m]
            if any(t[k] not in (0, 1) for k in METRICS) or t["tokens"] <= 0:
                raise ValueError("bad score or missing usage")
            if (t["grade"] == "E") != bool(t["length"]):
                raise ValueError("pilot requires empty and length to coincide")
    return rows


def retry(truncated, context_changed):
    """Only the first call's finish signal and local retrieval delta are visible."""
    return bool(truncated and context_changed)


def replay(rows, first, fallback=None):
    outputs = []
    for r in rows:
        a = r[first]
        rerun = fallback is not None and retry(a["length"], r["different_context"])
        final = r[fallback] if rerun else a
        outputs.append(
            {
                **final,
                "tokens": a["tokens"] + (final["tokens"] if rerun else 0),
                "calls": 1 + int(rerun),
            }
        )
    return outputs


def evaluate(rows, policy, first, fallback=None):
    base = [r[policy["baseline"]] for r in rows]
    trial = replay(rows, first, fallback)
    paired = {}
    for k in ("semantic", "checked", "em", "all"):
        paired[k] = {
            label: [
                r["index"]
                for r, b, t in zip(rows, base, trial, strict=True)
                if t[k] - b[k] == d
            ]
            for label, d in (("gain", 1), ("loss", -1))
        }
    changes = {k: len(v["gain"]) - len(v["loss"]) for k, v in paired.items()}
    wrong = [
        r["index"]
        for r, b, t in zip(rows, base, trial, strict=True)
        if b["grade"] == "E" and t["grade"] in ("W", "G")
    ]
    totals = {k: sum(t[k] for t in trial) for k in (*METRICS, "calls", "tokens")}
    limits = [
        (
            "semantic_regression",
            len(paired["semantic"]["loss"]) > policy["max_new_semantic_losses"],
        ),
        ("em_regression", len(paired["em"]["loss"]) > policy["max_new_em_losses"]),
        ("empty_to_wrong", len(wrong) > policy["max_empty_to_wrong"]),
        ("check_regression", bool(paired["checked"]["loss"])),
        (
            "call_budget",
            totals["calls"] * 100 > len(rows) * (100 + policy["max_extra_calls_pct"]),
        ),
        (
            "token_budget",
            totals["tokens"] * 100
            > sum(b["tokens"] for b in base) * (100 + policy["max_extra_tokens_pct"]),
        ),
    ]
    reasons = [label for label, failed in limits if failed]
    status = "reject" if reasons else "validate"
    if not reasons and (
        changes["semantic"] < policy["min_net_semantic"]
        or changes["em"] < policy["min_net_em"]
    ):
        status = "hold"
        reasons.append("no_primary_gain")
    return {
        "first": first,
        "fallback": fallback,
        "totals": totals,
        "paired": paired,
        "net": changes,
        "empty_to_wrong": wrong,
        "status": status,
        "reasons": reasons,
    }


def diagnose(rows, mode):
    groups = {}
    for r in rows:
        t = r[mode]
        if t["length"]:
            category = "truncated"
        elif t["grade"] != t["second"] or t["em"] and not t["semantic"]:
            category = "judge_conflict"
        elif not t["semantic"]:
            category = "reader_or_label" if t["all"] else "incomplete_evidence"
        elif not t["em"]:
            category = "em_only_miss"
        else:
            continue
        groups.setdefault(category, []).append(r["index"])
    return groups


def feedback(candidate):
    """Join paired outcomes offline. Never pass these IDs to retrieval."""
    paired = candidate["paired"]
    added = set(paired["all"]["gain"])
    wins = set(paired["semantic"]["gain"])
    losses = set(paired["semantic"]["loss"])
    risks = set(candidate["empty_to_wrong"])
    for metric in ("semantic", "em", "checked"):
        risks.update(paired[metric]["loss"])
    return {
        "added_evidence_and_win": sorted(added & wins),
        "added_evidence_and_loss": sorted(added & losses),
        "added_evidence_no_semantic_change": sorted(added - wins - losses),
        "lost_evidence_and_loss": sorted(set(paired["all"]["loss"]) & losses),
        "loss_without_evidence_drop": sorted(losses - set(paired["all"]["loss"])),
        "guard": sorted(risks),
    }


def review_round(candidates, previous):
    """Compare each sibling against the same prior round, then merge risks."""
    guard = set(previous)
    for candidate in candidates:
        info = feedback(candidate)
        risks = set(info["guard"])
        info["repeated_risks"] = sorted(risks & previous)
        info["new_risks"] = sorted(risks - previous)
        candidate["feedback"] = info
        guard.update(risks)
    return guard


def cycle(rows, policy):
    if len({r["index"] for r in rows}) != len(rows):
        raise ValueError("duplicate feedback index")
    base = policy["baseline"]
    other = policy["alternative"]
    groups = diagnose(rows, base)
    baseline = replay(rows, base)
    totals = {k: sum(t[k] for t in baseline) for k in (*METRICS, "tokens", "calls")}
    rounds = []
    if not 1 <= policy["max_rounds"] <= 2:
        raise ValueError("unsupported round budget")
    proposal = evaluate(rows, policy, other)
    rounds.append([proposal])
    guard = review_round(rounds[0], set())
    # A losing proposal stays a research branch, never the incumbent.
    if policy["max_rounds"] > 1:
        parents = [(base, other), (other, base)]
        refinements = [
            evaluate(rows, policy, a, b)
            for a, b in parents
            if any(retry(r[a]["length"], r["different_context"]) for r in rows)
        ]
        if refinements:
            guard = review_round(refinements, guard)
            rounds.append(refinements)
    eligible = [t for rnd in rounds for t in rnd if t["status"] == "validate"]
    best = max(
        eligible,
        key=lambda t: (t["net"]["semantic"], t["net"]["em"], -t["totals"]["tokens"]),
        default=None,
    )
    action = "independent_validation" if best else "design_new_experiment"
    if best:
        plan = {"candidate": [best["first"], best["fallback"]], "data": "unseen"}
    elif groups.get("truncated"):
        plan = {
            "hypothesis": "retry_only_empty_length",
            "trigger": "length_and_empty",
            "max_retries": 1,
            "compare_output_caps": [1200, 2400],
            "data": "development",
            "protect": "all_non_triggered_answers",
            "target_count": len(groups["truncated"]),
            "max_extra_calls": len(rows) * policy["max_extra_calls_pct"] // 100,
            "max_extra_tokens": totals["tokens"]
            * policy["max_extra_tokens_pct"]
            // 100,
            "requires_live_inference": True,
            "incomplete_budget_action": "pause_without_selection",
        }
    else:
        plan = {"hypothesis": "inspect_remaining_errors", "data": "development"}
    if not best:
        plan["development_regression_indices"] = sorted(guard)
        plan["full_replay_required"] = True
        if any(c["empty_to_wrong"] for rnd in rounds for c in rnd):
            plan["check_empty_to_wrong"] = True
    return {
        "baseline": totals,
        "n": len(rows),
        "diagnosis": groups,
        "rounds": rounds,
        "next": action,
        "plan": plan,
        "provider_calls": 0,
        "promotion": False,
    }


def run(destination=OUTPUT):
    policy = json.loads(POLICY.read_text(encoding="utf8"))
    rows = read_inputs(policy)
    result = cycle(rows, policy)
    result["policy"] = policy
    result["controller_sha256"] = fingerprint(
        Path(__file__).read_bytes().replace(b"\r\n", b"\n")
    )
    payload = json.dumps(result, sort_keys=True, indent=2) + "\n"
    path = destination / (fingerprint(payload.encode())[:20] + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_text(encoding="utf8") != payload:
            raise ValueError("history collision")
    else:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(payload)
    print("baseline", policy["baseline"], result["baseline"])
    print("failure groups", {k: len(v) for k, v in result["diagnosis"].items()})
    for i, rnd in enumerate(result["rounds"], 1):
        for t in rnd:
            print(i, t["first"], t["fallback"], t["status"], t["reasons"], t["totals"])
            print("feedback", t["feedback"])
    print(result["next"], result["plan"])
    print(path)
    return path


if __name__ == "__main__":
    run()
