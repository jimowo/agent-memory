"""Leave one conversation out. Each fit uses one suite and a single first route.

All deployable decision scores are computed before joining held-out outcomes.
NumPy is an optional benchmark dependency, never needed by the memory runtime.
"""

from collections import Counter
from dataclasses import dataclass

import numpy as np

from .inputs110 import MODES, check

# These are decisions about which signals are available at inference time.
# In particular QA contains question + draft-only cues (no evidence matching).
DRAFT_ONLY = frozenset(
    {
        "a_empty",
        "a_hedging",
        "a_is_refusal",
        "a_nonempty",
        "a_question_overlap",
        "a_refusal_or_empty",
        "a_token_count",
    }
)
STAGES = ("constant", "question", "retrieval", "draft", "combined")
RIDGE = 0.10
MARGIN = 0.10
FIRSTS = {"beam": ("graph",), "locomo": ("default", "graph")}
# A new candidate was obtained with its own historical reader; replacing the
# first answer is observable. The effect of adding documents alone is not.
SECOND = {
    ("beam", "graph"): "rc",
    ("locomo", "default"): "graph",
    ("locomo", "graph"): "default",
}


def select_features(names, stage):
    check(stage in STAGES, "unknown feature stage")
    return [
        j
        for j, key in enumerate(names)
        if (
            (stage != "constant" and key.startswith("q_"))
            or (stage in ("retrieval", "combined") and key.startswith("e_"))
            or (stage == "draft" and key in DRAFT_ONLY)
            or (stage == "combined" and key.startswith("a_"))
        )
    ]


def folds(groups):
    groups = np.asarray(groups)
    check(
        groups.ndim == 1 and len(np.unique(groups)) >= 2, "need separate conversations"
    )
    for group in np.unique(groups):
        yield np.flatnonzero(groups != group), np.flatnonzero(groups == group)


def ridge(x, y, test):
    """Training-only scale, constant-column removal, clipping and intercept."""
    mu = x.mean(axis=0)
    sigma = x.std(axis=0)
    keep = sigma > 1e-10
    center = y.mean(axis=0)
    if not keep.any():
        return np.tile(center, (len(test), 1))

    def scaled(values):
        return np.clip((values[:, keep] - mu[keep]) / sigma[keep], -5, 5)

    a, b = scaled(x), scaled(test)
    intercept = a.mean(axis=0)
    a -= intercept
    weights = np.linalg.solve(
        a.T @ a + RIDGE * len(a) * np.eye(a.shape[1]), a.T @ (y - center)
    )
    return center + (b - intercept) @ weights


def crossfit(features, targets, partitions):
    predictions = np.full(targets.shape, np.nan)
    covered = np.zeros(len(targets), dtype=int)
    for train, test in partitions:
        check(
            not np.intersect1d(train, test).size and len(train) and len(test),
            "invalid fold",
        )
        predictions[test] = ridge(features[train], targets[train], features[test])
        covered[test] += 1
    check(
        (covered == 1).all() and np.isfinite(predictions).all(),
        "incomplete held-out prediction",
    )
    # Keep model comparisons stable across numerical libraries. All target
    # columns are expected scores or binary probabilities on the unit interval.
    return np.round(np.clip(predictions, 0.0, 1.0), 8)


def choose(expected, first, margin=0.0):
    """Keep first when tied. No cost, test labels or reference metadata needed."""
    pick = np.argmax(expected, axis=1)
    top = expected[np.arange(len(pick)), pick]
    edge = np.round(top - expected[:, first], 8)
    return np.where((edge > 0) & (edge >= margin), pick, first)


def within_auc(labels, prediction, partitions):
    """AUROC using only positive/negative pairs scored by the very same fit."""
    pairs = points = 0
    for _, test in partitions:
        target = labels[test].astype(bool)
        positive = prediction[test][target]
        negative = np.sort(prediction[test][~target])
        pairs += len(positive) * len(negative)
        points += int(np.searchsorted(negative, positive, side="left").sum())
        points += int(np.searchsorted(negative, positive, side="right").sum())
    return round(points / (2 * pairs), 6) if pairs else None


def rounded(x):
    return round(float(x), 6)


def bootstrap(groups, draws=10000, seed=110):
    """Return paired, question-weighted percentile intervals, sampling conversations."""
    _, reverse, counts = np.unique(groups, return_inverse=True, return_counts=True)
    reverse = reverse.reshape(-1)
    n = len(counts)
    weights = np.random.default_rng(seed).multinomial(n, [1 / n] * n, size=draws)
    denominator = weights @ counts

    def interval(delta):
        totals = np.bincount(reverse, weights=delta)
        return [
            rounded(x)
            for x in np.percentile((weights @ totals) / denominator, (2.5, 97.5))
        ]

    return interval


@dataclass
class Study:
    records: list
    columns: list
    matrix: np.ndarray
    first_name: str
    second_name: str

    def __post_init__(self):
        self.first = MODES.index(self.first_name)
        self.second = MODES.index(self.second_name)
        self.n = len(self.records)
        self.groups = np.array([r["group"] for r in self.records])
        self.partitions = list(folds(self.groups))
        self.ci = bootstrap(self.groups)
        self.scores = np.array(
            [[r["scores"][m] for m in MODES] for r in self.records], dtype=float
        )
        self.costs = np.array(
            [[r["cost"][m] for m in MODES] for r in self.records], dtype=float
        )
        check(
            self.matrix.shape == (self.n, len(self.columns))
            and np.isfinite(self.matrix).all(),
            "missing or nonfinite features",
        )
        check(((self.scores >= 0) & (self.scores <= 1)).all(), "invalid scores")
        self.y0 = self.scores[:, self.first]
        self.best = self.scores.max(axis=1)
        self.ties = self.scores == self.best[:, None]
        self.unique = self.ties.sum(axis=1) == 1
        self.delta = self.scores[:, self.second] - self.y0
        self.labels = {
            "full": self.y0 == 1,
            "opportunity": self.best > self.y0,
            "gain": self.delta > 0,
            "harm": self.delta < 0,
        }
        self.targets = np.column_stack([self.scores, *self.labels.values()])

    def fit(self, subset):
        return crossfit(self.matrix[:, subset], self.targets, self.partitions)

    def selected(self, pick):
        return self.scores[np.arange(self.n), pick]

    def route(self, pick, stage, reference=None):
        y = self.selected(pick)
        diffs = y - self.y0
        switched = pick != self.first
        cost = self.costs[np.arange(self.n), pick]
        # q-only and constant choose before reading. With QE the probe costs
        # local retrieval only, while draft/combined must pay the first reader.
        if stage in ("draft", "combined", "nested"):
            cost = cost + switched * self.costs[:, self.first]
        match = y == self.best
        info = {
            "score": rounded(100 * y.mean()),
            "delta_pp": rounded(100 * diffs.mean()),
            "ci_pp": self.ci(100 * diffs),
            "regret_pp": rounded(100 * (self.best - y).mean()),
            "best_including_ties": int(match.sum()),
            "unique_best_hit": int((match & self.unique).sum()),
            "switches": int(switched.sum()),
            "up": int((diffs > 0).sum()),
            "down": int((diffs < 0).sum()),
            "full_to_zero": int(((self.y0 == 1) & (y == 0)).sum()),
            "gross_gain": rounded(diffs[diffs > 0].sum()),
            "gross_loss": rounded(-diffs[diffs < 0].sum()),
            "tokens_mean": rounded(cost.mean())
            if stage != "retrieval" or self.first_name == "graph"
            else None,
            "mix": dict(sorted(Counter(MODES[k] for k in pick).items())),
        }
        if reference is not None:
            info["vs_question_pp"] = rounded(100 * (y - reference).mean())
            info["vs_question_ci_pp"] = self.ci(100 * (y - reference))
        return info

    def errors(self, pred):
        """Per-row proper losses, not substitutes for the original QA scores."""
        residual = self.scores - pred[:, : len(MODES)]
        losses = {
            "route_mse": (residual**2).mean(axis=1),
            "relative_mse": residual.var(axis=1),
            "initial_mse": (self.y0 - pred[:, self.first]) ** 2,
            "net_gain_mse": (self.delta - (pred[:, self.second] - pred[:, self.first]))
            ** 2,
        }
        for j, (label, y) in enumerate(self.labels.items(), len(MODES)):
            losses[label + "_brier"] = (y - pred[:, j]) ** 2
        return losses

    def summarize(self, predictions, question):
        def choices(p, margin=0.0):
            return choose(p[:, : len(MODES)], self.first, margin)

        q_picks = choices(question)
        q_errors = self.errors(question)
        result = {}
        for stage, pred in predictions.items():
            picks = choices(pred)
            margin_picks = choices(pred, MARGIN)
            fixed_pair = np.where(
                np.round(pred[:, self.second] - pred[:, self.first], 8) >= MARGIN,
                self.second,
                self.first,
            )
            metrics = {}
            for key, loss in self.errors(pred).items():
                change = q_errors[key] - loss
                metrics[key] = {
                    "value": rounded(loss.mean()),
                    "reduction_vs_question": rounded(change.mean()),
                    "ci": self.ci(change),
                }
            for i, (key, y) in enumerate(self.labels.items(), len(MODES)):
                metrics[key + "_auc"] = within_auc(y, pred[:, i], self.partitions)
            result[stage] = {
                "metrics": metrics,
                "choose": self.route(picks, stage, self.selected(q_picks)),
                "conservative": self.route(
                    margin_picks, stage, self.selected(choices(question, MARGIN))
                ),
                "fixed_pair": self.route(fixed_pair, stage),
            }
        return result

    def screen(self, question):
        """Incremental single-feature probes. Rank by held-out loss, never refit on it."""
        baseline = self.errors(question)
        q_subset = select_features(self.columns, "question")
        before = self.selected(choose(question[:, : len(MODES)], self.first))
        report = {}
        for j, feature in enumerate(self.columns):
            if j in q_subset or self.matrix[:, j].std() <= 1e-10:
                continue
            pred = self.fit(q_subset + [j])
            chosen = self.selected(choose(pred[:, : len(MODES)], self.first))
            winner = self.best - chosen
            improvement = {
                "score_pp": 100 * (chosen - before),
                "best_rate_pp": 100
                * ((winner == 0).astype(float) - (self.best == before)),
            }
            for key, loss in self.errors(pred).items():
                improvement[key] = baseline[key] - loss
            report[feature] = {
                key: {
                    "mean": rounded(diff.mean()),
                    "positive_folds": sum(
                        int(diff[ix].mean() > 1e-10) for _, ix in self.partitions
                    ),
                    "ci": self.ci(diff),
                }
                for key, diff in improvement.items()
            }
        return report

    def nested(self):
        """Choose one additional signal *within* each training set.

        Each objective has its own choice. Never choose a signal using an
        outer-test outcome, even indirectly through other folds' predictions.
        """
        base = select_features(self.columns, "question")
        objectives = (
            "relative_mse",
            "initial_mse",
            "net_gain_mse",
            "gain_brier",
            "harm_brier",
        )
        assigned = {key: {} for key in objectives}
        outputs = {key: np.empty_like(self.targets) for key in objectives}
        for train, test in self.partitions:
            groups = self.groups[train]
            inner = list(folds(groups))
            candidates = [None] + [
                j
                for j in range(len(self.columns))
                if j not in base and self.matrix[train, j].std() > 1e-10
            ]
            best = {}
            y = self.targets[train]
            for j in candidates:
                cols = base if j is None else [*base, j]
                estimated = crossfit(self.matrix[train][:, cols], y, inner)
                error = y - estimated
                scores = error[:, : len(MODES)]
                losses = {
                    "relative_mse": scores.var(axis=1).mean(),
                    "initial_mse": (scores[:, self.first] ** 2).mean(),
                    "net_gain_mse": (
                        (scores[:, self.first] - scores[:, self.second]) ** 2
                    ).mean(),
                    "gain_brier": (
                        error[:, len(MODES) + list(self.labels).index("gain")] ** 2
                    ).mean(),
                    "harm_brier": (
                        error[:, len(MODES) + list(self.labels).index("harm")] ** 2
                    ).mean(),
                }
                for key, value in losses.items():
                    if key not in best or value < best[key][0] - 1e-12:
                        best[key] = (value, j, cols)
            for key, (_, j, cols) in best.items():
                assigned[key][str(self.groups[test[0]])] = (
                    self.columns[j] if j is not None else "question"
                )
                outputs[key][test] = np.round(
                    ridge(
                        self.matrix[train][:, cols], y, self.matrix[test][:, cols]
                    ).clip(0, 1),
                    8,
                )
        check(
            all(np.isfinite(p).all() for p in outputs.values()),
            "invalid nested predictions",
        )
        return assigned, outputs

    def run(self):
        pred = {
            stage: self.fit(select_features(self.columns, stage)) for stage in STAGES
        }
        assignments, held = self.nested()
        pred["nested"] = held["relative_mse"]
        errors = self.errors(pred["question"])
        nested = {}
        for key, estimate in held.items():
            loss = self.errors(estimate)[key]
            improvement = errors[key] - loss
            nested[key] = {
                "selected": assignments[key],
                "loss": rounded(loss.mean()),
                "reduction_vs_question": rounded(improvement.mean()),
                "ci": self.ci(improvement),
            }
        result = {
            "n": self.n,
            "conversations": len(self.partitions),
            "first": self.first_name,
            "second": self.second_name,
            "initial_score": rounded(100 * self.y0.mean()),
            "oracle_score": rounded(100 * self.best.mean()),
            "unique_best": int(self.unique.sum()),
            "positives": {label: int(y.sum()) for label, y in self.labels.items()},
            "stages": self.summarize(pred, pred["question"]),
            "individual": self.screen(pred["question"]),
            "nested_selection": nested,
        }
        # The full OOF vectors enable per-question audit without publishing text.
        decisions = []
        picks = {key: choose(p[:, : len(MODES)], self.first) for key, p in pred.items()}
        for i, r in enumerate(self.records):
            decisions.append(
                {
                    "id": r["id"],
                    "first": self.first_name,
                    "holdout": r["group"],
                    "pick": {key: MODES[index[i]] for key, index in picks.items()},
                    "pred": {
                        stage: values[i].tolist() for stage, values in pred.items()
                    },
                }
            )
        return result, decisions


def analyze(data, names, features):
    check(
        len(set(names)) == len(names)
        and all(k.startswith(("a_", "q_", "e_")) for k in names),
        "only named stage features are permitted",
    )
    check(
        len(data) == len(features) and {r["id"] for r in data} == features.keys(),
        "feature ID mismatch",
    )
    q = select_features(names, "question")
    report, details = {}, []
    for name, modes in FIRSTS.items():
        subset = sorted((r for r in data if r["name"] == name), key=lambda r: r["id"])
        for row in subset:
            uid = row["id"]
            check(row["group"] == uid.rsplit("_", 1)[0], "conversation mismatch")
            check(features[uid].keys() == {"id", *modes}, "unexpected route")
            check(
                all(len(features[uid][mode]) == len(names) for mode in modes),
                "feature dimension mismatch",
            )
            if name == "locomo":
                check(
                    all(
                        features[uid]["graph"][idx] == features[uid]["default"][idx]
                        for idx in q
                    ),
                    "question features changed between routes",
                )
        for mode in modes:
            matrix = np.array([features[r["id"]][mode] for r in subset], dtype=float)
            study = Study(subset, names, matrix, mode, SECOND[name, mode])
            case, preds = study.run()
            report[name + "_" + mode] = case
            details.extend(preds)
    return report, details
