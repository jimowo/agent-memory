"""Reproduce paired review, held-conversation predictions and trace diagnostics.

The default path only reads the published, text-free data. No external calls.
Use --export explicitly to regenerate the tables after changing the analysis.
"""

import argparse
import csv
import io
import json
from collections import Counter
from statistics import fmean

from .inputs110 import MODES, N_GROUPS, OUT, SUITES, check, check_freeze, indexed, rows

SIGNALS = (
    "q_token_count",
    "e_coverage_top1",
    "e_coverage_top3",
    "e_rank_weighted_coverage",
    "e_time_coverage",
    "e_session_count",
    "e_conflict_number",
    "a_empty",
    "a_is_refusal",
    "a_question_overlap",
    "a_support_max",
    "a_unsupported_terms",
)
TARGETS = [*MODES, "full", "opportunity", "gain", "harm"]


def counts(data, first, second):
    """Directional changes on an identical question set. No rounded comparisons."""
    before = [r["scores"][first] for r in data]
    after = [r["scores"][second] for r in data]
    delta = [y - x for x, y in zip(before, after, strict=True)]
    return {
        "n": len(data),
        "initial_full": before.count(1),
        "up": sum(x > 0 for x in delta),
        "down": sum(x < 0 for x in delta),
        "same": delta.count(0),
        "gross_up": round(sum(x for x in delta if x > 0), 8),
        "gross_down": round(-sum(x for x in delta if x < 0), 8),
        "net_pp": round(100 * fmean(delta), 6) if delta else None,
        "full_to_zero": sum(
            x == 1 and y == 0 for x, y in zip(before, after, strict=True)
        ),
        "display_zero_changes": [
            r["id"] for r, d in zip(data, delta, strict=True) if d and round(d, 6) == 0
        ],
    }


def audit(records):
    from .review110 import BASELINES

    summary = {}
    for name, n in SUITES.items():
        ref = BASELINES[name]
        data = [r for r in records if r["name"] == name]
        check(len(data) == n, name + " coverage")
        check(
            len({r["id"].rsplit("_", 1)[0] for r in data}) == N_GROUPS[name],
            name + " groups",
        )
        case_sets = {
            "recoverable": [r for r in data if r["gain"] > 0],
            "any_worse": [r for r in data if r["losers"]],
            "can_move_both_ways": [r for r in data if r["losers"] and r["gain"] > 0],
            "cascade_loss": [r for r in data if r["cascade_delta"] < 0],
            "safe_loss": [r for r in data if r["safe_delta"] < 0],
            "graph_better": [
                r for r in data if r["scores"]["graph"] > r["scores"]["default"]
            ],
            "default_better": [
                r for r in data if r["scores"]["graph"] < r["scores"]["default"]
            ],
        }
        cases = {}
        for label, subset in case_sets.items():
            cases[label] = {
                "n": len(subset),
                "categories": dict(
                    sorted(Counter(str(r["cat"]) for r in subset).items())
                ),
                "chosen_best": dict(sorted(Counter(r["best"] for r in subset).items())),
                "sum_headroom": round(sum(r["gain"] for r in subset), 6),
                "conflicting_signals": sum(
                    r["signals"]["e_conflict_number"] == 1 for r in subset
                ),
                "refusals": sum(r["signals"]["a_is_refusal"] == 1 for r in subset),
                "empty": sum(r["signals"]["a_empty"] == 1 for r in subset),
                "means": {
                    k: round(fmean(r["signals"][k] for r in subset), 6) for k in SIGNALS
                }
                if subset
                else {},
            }
        changes = {m: counts(data, ref, m) for m in MODES}
        for key in ("cascade", "safe"):
            tmp = [
                dict(r, scores={**r["scores"], key: r["scores"][r[key]]}) for r in data
            ]
            changes[key] = counts(tmp, ref, key)
        expected = (142, 48, 12, 137, 92) if name == "beam" else (79, 26, 1, 68, 212)
        actual = tuple(
            cases[k]["n"]
            for k in (
                "recoverable",
                "cascade_loss",
                "safe_loss",
                "graph_better",
                "default_better",
            )
        )
        check(actual == expected, f"{name}: frozen bidirectional counts {actual}")
        summary[name] = {
            "reference": ref,
            "cases": cases,
            "changes": changes,
            "oracle_extra_points": round(sum(r["gain"] for r in data), 6),
            "top_tie_count": sum(len(r["ties"]) > 1 for r in data),
            "ties_changed_route": sum(
                r["best"] != ref and r["gain"] == 0 for r in data
            ),
        }
    return summary


def matched_score(trace, stage, record):
    modes = trace[stage + "_matches"]
    check(
        len(modes) == len(set(modes)) and set(modes) <= set(MODES),
        "invalid matched routes",
    )
    values = {record["scores"][m] for m in modes}
    check(len(values) <= 1, "identical answers with inconsistent labels")
    return next(iter(values), None)


def paired_bounds(pairs):
    """Report partial identification instead of imputing grades for private drafts."""
    known = [(a, b) for a, b in pairs if a is not None]
    missing = [b for a, b in pairs if a is None]
    gains = sum(b > a for a, b in known)
    losses = sum(b < a for a, b in known)
    observed = sum(b - a for a, b in known)
    bound = observed + sum(missing)
    denom = len(pairs)
    return {
        "n": denom,
        "observed": len(known),
        "unknown": len(missing),
        "up": gains,
        "down": losses,
        "same": len(known) - gains - losses,
        "observed_net_points": round(observed, 6),
        "possible_up": [gains, gains + sum(b > 0 for b in missing)],
        "possible_down": [losses, losses + sum(b < 1 for b in missing)],
        "possible_net_pp": [
            round(100 * value / denom, 6) for value in (bound - len(missing), bound)
        ]
        if denom
        else None,
    }


def squared_reduction_bounds(lo, hi, baseline, candidate):
    """Sharp bounds per item, with the same unknown target in both losses."""
    import numpy as np

    check(np.all(lo <= hi), "invalid score interval")
    # (y-b)^2 - (y-c)^2 is affine in y. Its extrema occur at the endpoints.
    left = (lo - baseline) ** 2 - (lo - candidate) ** 2
    right = (hi - baseline) ** 2 - (hi - candidate) ** 2
    return np.minimum(left, right), np.maximum(left, right)


def trace_prediction_bounds(keys, columns):
    """Test pre-answer and downstream uplift predictions without filling score gaps.

    The prior fit only sees exact matches in training. The final fit can use
    every training answer. Both use *only* pre-decision features. Contrasting
    their predictions gives a deliberately simple uplift estimate, which can
    be biased by selection. We evaluate it on every held-out question with
    finite-sample bounds. Expansion is a reporting subgroup, never a feature.
    """
    import numpy as np

    from .predict110 import STAGES, crossfit, folds, rounded, select_features

    groups = [uid.rsplit("_", 1)[0] for uid, *_ in keys]
    x = np.array([r[1] for r in keys], dtype=float)
    before = np.array([r[2] for r in keys], dtype=float)
    after = np.array([r[3] for r in keys], dtype=float)
    expanded = np.array([r[4] for r in keys], dtype=bool)
    known = np.isfinite(before)
    check(
        x.shape == (len(keys), len(columns)) and np.isfinite(x).all(),
        "invalid full trace feature matrix",
    )
    partitions = list(folds(groups))
    observed_train = [(tr[known[tr]], te) for tr, te in partitions]
    subsets = {key: select_features(columns, key) for key in STAGES}
    for key in (
        "a_is_refusal",
        "a_question_overlap",
        "e_coverage_top1",
        "e_coverage_top3",
    ):
        subsets[key] = [*subsets["question"], columns.index(key)]
    predictions = {}
    for variant, indices in subsets.items():
        prior = crossfit(x[:, indices], before[:, None], observed_train)[:, 0]
        final = crossfit(x[:, indices], after[:, None], partitions)[:, 0]
        predictions[variant] = {"initial_score": prior, "net_gain": final - prior}
    lo = np.where(known, before, 0.0)
    hi = np.where(known, before, 1.0)
    results = {}
    for target, lower, upper in (
        ("initial_score", lo, hi),
        ("net_gain", after - hi, after - lo),
    ):
        results[target] = {}
        for variant, pred in predictions.items():
            bounds = squared_reduction_bounds(
                lower, upper, predictions["question"][target], pred[target]
            )
            results[target][variant] = {
                "all": [rounded(b.mean()) for b in bounds],
                "expanded": [rounded(b[expanded].mean()) for b in bounds]
                if expanded.any()
                else None,
            }
    return results


def trace_audit(records, traces, columns):
    import numpy as np

    from .predict110 import (
        STAGES,
        bootstrap,
        crossfit,
        folds,
        rounded,
        select_features,
        within_auc,
    )

    summary = {}
    for name in SUITES:
        data = [r for r in records if r["name"] == name]
        case = {}
        for stage in ("initial", "prior"):
            keys, pairs, expanded, residual, population = [], [], [], [], []
            for row in data:
                t = traces[row["id"]]
                y0 = matched_score(t, stage, row)
                post = row["scores"]["default"]
                pair = (y0, post)
                pairs.append(pair)
                more = t["liteftp_added"] > 0 or (
                    stage == "initial" and t["ars_added"] > 0
                )
                population.append((row["id"], t[stage], y0, post, more))
                if more:
                    expanded.append(pair)
                if t["residual_added"] > 0:
                    residual.append(pair)
                if y0 is not None:
                    keys.append((row["id"], t[stage], y0, post))
            section = {
                "all": paired_bounds(pairs),
                "expanded": paired_bounds(expanded),
                "residual": paired_bounds(residual),
                "mse_reduction_bounds": trace_prediction_bounds(population, columns),
            }
            # Outcomes are only observable for exact, same-question matches.
            # Model labels do not include misses; their coverage and bounds stay visible.
            groups = np.array([uid.rsplit("_", 1)[0] for uid, *_ in keys])
            x = np.array([v for _, v, _, _ in keys])
            y = np.array(
                [[a, a == 1, b - a, b > a, b < a] for _, _, a, b in keys], dtype=float
            )
            check(
                np.isfinite(x).all() and x.shape == (len(y), len(columns)),
                "invalid trace matrix",
            )
            partitions = list(folds(groups))
            ci = bootstrap(groups)
            truth = y.copy()
            y[:, 2] = (y[:, 2] + 1) / 2
            pred = {}
            for variant in STAGES:
                estimates = crossfit(
                    x[:, select_features(columns, variant)], y, partitions
                )
                estimates[:, 2] = estimates[:, 2] * 2 - 1
                pred[variant] = estimates
            tested = {}
            for j, target in enumerate(
                ("initial_score", "full", "net_gain", "gain", "harm")
            ):
                rare = j in (3, 4) and (
                    truth[:, j].sum() < 20 or len(set(groups[truth[:, j] > 0])) < 5
                )
                if rare or (
                    j == 2
                    and (
                        (truth[:, j] != 0).sum() < 20
                        or len(set(groups[truth[:, j] != 0])) < 5
                    )
                ):
                    tested[target] = {"insufficient_events": True}
                    continue
                reference = (truth[:, j] - pred["question"][:, j]) ** 2
                by_stage = {}
                for variant, estimate in pred.items():
                    err = (truth[:, j] - estimate[:, j]) ** 2
                    result = {
                        "mse": rounded(err.mean()),
                        "reduction_vs_question": rounded((reference - err).mean()),
                        "ci": ci(reference - err),
                    }
                    if j in (1, 3, 4):
                        result["auc"] = within_auc(
                            truth[:, j], estimate[:, j], partitions
                        )
                    by_stage[variant] = result
                tested[target] = by_stage
            section["matched_only"] = tested
            case[stage] = section
        case["ars_changes"] = sum(traces[r["id"]]["ars_changed"] for r in data)
        case["liteftp_changes"] = sum(traces[r["id"]]["liteftp_changed"] for r in data)
        case["scans"] = sum(traces[r["id"]]["scanned"] for r in data)
        summary[name] = case
    return summary


def evidence_bins(data, features, columns, first, second):
    by_signal = {}
    for key in (
        "a_is_refusal",
        "a_empty",
        "a_question_overlap",
        "e_rank_weighted_coverage",
        "e_coverage_top1",
        "e_coverage_top3",
        "a_support_max",
    ):
        j = columns.index(key)
        # Descriptive halves only. No held-out policy uses a selected cutoff.
        by_signal[key] = {}
        for hi, label in [(False, "below_half"), (True, "at_least_half")]:
            subset = [r for r in data if (features[r["id"]][first][j] >= 0.5) == hi]
            by_signal[key][label] = counts(subset, first, second)
    return by_signal


def case_table(records, traces, decisions):
    """One row per question including all ties, reversals and trace observability."""
    lines = io.StringIO()
    fields = [
        "id",
        "cat",
        "ref",
        *MODES,
        "best",
        "ties",
        "gain",
        "losers",
        "cascade",
        "cascade_delta",
        "safe",
        "safe_delta",
        "improvable",
        "cascade_loss",
        "safe_loss",
        "display_zero_loss",
        "graph_minus_default",
        "initial_changed",
        "initial_score",
        "prior_score",
        "ars_added",
        "liteftp_added",
        "residual_added",
        "liteftp_changed",
        "draft_pick",
        "combined_pick",
        "nested_pick",
        *SIGNALS,
    ]
    out = csv.DictWriter(lines, fields, lineterminator="\n")
    out.writeheader()
    for row in records:
        uid = row["id"]
        t = traces[uid]
        picks = decisions[uid, row["ref"]]["pick"]
        entry = {key: row[key] for key in fields if key in row}
        entry.update(row["scores"])
        entry.update(row["signals"])
        entry.update(
            ties="|".join(row["ties"]),
            losers="|".join(row["losers"]),
            improvable=int(row["gain"] > 0),
            cascade_loss=int(row["cascade_delta"] < 0),
            safe_loss=int(row["safe_delta"] < 0),
            display_zero_loss=int(
                any(
                    v < 0 and round(v, 6) == 0
                    for v in (row["safe_delta"], row["cascade_delta"])
                )
            ),
            graph_minus_default=row["scores"]["graph"] - row["scores"]["default"],
            initial_changed=int("default" not in t["initial_matches"]),
            initial_score=matched_score(t, "initial", row),
            prior_score=matched_score(t, "prior", row),
            ars_added=t["ars_added"],
            liteftp_added=t["liteftp_added"],
            residual_added=t["residual_added"],
            liteftp_changed=int(t["liteftp_changed"]),
            draft_pick=picks["draft"],
            combined_pick=picks["combined"],
            nested_pick=picks["nested"],
        )
        out.writerow(entry)
    return lines.getvalue()


def build():
    from .predict110 import FIRSTS, MARGIN, RIDGE, SECOND, analyze
    from .review110 import review_rows
    from .route101 import MODES as frozen_modes
    from .route101 import load

    check_freeze()
    check(tuple(frozen_modes) == MODES, "frozen route order changed")
    data = load()
    review = review_rows(data)
    meta = json.loads((OUT / "columns.json").read_bytes())
    columns = meta["columns"]
    features = indexed(rows(OUT / "features.jsonl"))
    traces = indexed(rows(OUT / "traces.jsonl"))
    check(
        features.keys() == traces.keys() == {r["id"] for r in review},
        "incomplete ID join",
    )
    for r in review:
        x = features[r["id"]][r["ref"]]
        r["signals"] = {k: x[columns.index(k)] for k in SIGNALS}
    directional = audit(review)
    trace_metrics = trace_audit(review, traces, columns)
    report, decisions = analyze(data, columns, features)
    for suite, choices in FIRSTS.items():
        suite_rows = [r for r in review if r["name"] == suite]
        for first in choices:
            name = suite + "_" + first
            case = report[name]
            check(
                case["n"] == SUITES[suite] and case["conversations"] == N_GROUPS[suite],
                name,
            )
            case["descriptive"] = evidence_bins(
                suite_rows, features, columns, first, SECOND[suite, first]
            )
    by_route = {(d["id"], d["first"]): d for d in decisions}
    check(len(by_route) == len(decisions) == 3480, "prediction coverage")
    text = case_table(review, traces, by_route)
    summary = {
        "version": "1.1.0rc1",
        "score_source": "omni101",
        "design": {
            "fold": "leave one conversation out within suite",
            "ridge_per_training_row": RIDGE,
            "threshold": MARGIN,
            "bootstrap_draws": 10000,
            "seed": 110,
            "prediction_columns": TARGETS,
        },
        "review": directional,
        "traces": trace_metrics,
        "studies": report,
    }
    return {
        "summary.json": json.dumps(
            summary, indent=2, ensure_ascii=False, allow_nan=False
        )
        + "\n",
        "cases.csv": text,
        "predictions.jsonl": "".join(
            json.dumps(d, separators=(",", ":"), allow_nan=False) + "\n"
            for d in decisions
        ),
    }, summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--export",
        action="store_true",
        help="rewrite analysis tables, never frozen inputs",
    )
    p.add_argument(
        "--case",
        metavar="ID",
        help="read one published de-identified case without NumPy",
    )
    args = p.parse_args()
    if args.case:
        check_freeze()
        with (OUT / "cases.csv").open(encoding="utf8", newline="") as f:
            row = next((r for r in csv.DictReader(f) if r["id"] == args.case), None)
        if not row:
            p.error("unknown case ID")
        print(json.dumps(row, ensure_ascii=False, indent=2))
        return
    outputs, summary = build()
    for filename, text in outputs.items():
        path = OUT / filename
        if args.export:
            path.write_text(text, encoding="utf8", newline="\n")
        else:
            check(text.encode() == path.read_bytes(), "analysis drift: " + filename)
    print(
        "1,940 questions, 9,700 frozen answer labels and 3,480 held-out routing decisions checked"
    )
    for key, obj in summary["studies"].items():
        print(key, obj["positives"])
        for stage, result in obj["stages"].items():
            choice = result["choose"]
            print(
                " ",
                stage,
                choice["score"],
                "up/down",
                choice["up"],
                choice["down"],
                choice["ci_pp"],
            )
    print("Exported" if args.export else "Verified", ", ".join(outputs))


if __name__ == "__main__":
    main()
