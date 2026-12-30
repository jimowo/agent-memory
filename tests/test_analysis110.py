"""Regression checks for the frozen route review and selective native labels."""

import csv
import io
import json
import unittest
from importlib.util import find_spec

from benchmarks.evidence110 import (
    matched_score,
    paired_bounds,
    squared_reduction_bounds,
)
from benchmarks.inputs110 import MODES, OUT, indexed, rows
from benchmarks.replay110 import exact_matches
from benchmarks.review110 import review_rows


class SelectiveTraceTests(unittest.TestCase):
    def test_exact_match_only(self):
        answers = {
            k: "unknown" if k in ("classic", "graph") else "opt in" for k in MODES
        }
        self.assertEqual(exact_matches("unknown", answers), ["classic", "graph"])
        for text in ("unknown ", "Unknown", "I don't know"):
            self.assertEqual(exact_matches(text, answers), [])
        row = {"scores": {k: float(k == "graph") for k in MODES}}
        self.assertIsNone(matched_score({"prior_matches": []}, "prior", row))
        self.assertEqual(matched_score({"prior_matches": ["classic"]}, "prior", row), 0)
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            matched_score({"prior_matches": ["classic", "graph"]}, "prior", row)

    def test_partial_identification(self):
        obj = paired_bounds([(0, 1), (1, 0), (0.5, 1), (None, 0.25), (None, 1)])
        self.assertEqual(
            [obj[k] for k in ("n", "observed", "up", "down", "unknown")],
            [5, 3, 2, 1, 2],
        )
        self.assertEqual(obj["possible_net_pp"], [-5, 35])
        self.assertEqual(obj["possible_up"], [2, 4])
        self.assertEqual(obj["possible_down"], [1, 2])
        self.assertIsNone(paired_bounds([])["possible_net_pp"])
        self.assertEqual(paired_bounds([(0.25, 0.5)])["possible_net_pp"], [25, 25])

    @unittest.skipUnless(find_spec("numpy"), "optional numerical benchmark")
    def test_bounded_differences_use_one_unknown_score(self):
        import numpy as np

        low = np.array([-1, 0, 0.25, -0.5])
        high = np.array([0, 1, 0.25, 0.5])
        base = np.array([-0.2, 0.2, 0.5, 0.1])
        new = np.array([-0.5, 0.8, 0.25, 0.1])
        a, b = squared_reduction_bounds(low, high, base, new)
        possible = []
        for target in np.linspace(low, high, 101):
            possible.append((target - base) ** 2 - (target - new) ** 2)
        np.testing.assert_allclose(a, np.min(possible, axis=0))
        np.testing.assert_allclose(b, np.max(possible, axis=0))
        self.assertEqual((a[2], b[2]), (0.0625, 0.0625))
        self.assertEqual((a[3], b[3]), (0, 0))
        with self.assertRaisesRegex(ValueError, "invalid score interval"):
            squared_reduction_bounds(high, low, base, new)


class PublishedAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = indexed(review_rows())
        cls.report = json.loads((OUT / "summary.json").read_bytes())
        cls.traces = indexed(rows(OUT / "traces.jsonl"))
        cls.cases = indexed(
            csv.DictReader(io.StringIO((OUT / "cases.csv").read_text(encoding="utf8")))
        )

    def test_casebook_and_floating_point(self):
        self.assertEqual(self.cases.keys(), self.data.keys())
        self.assertEqual(self.traces.keys(), self.data.keys())
        for uid, row in self.data.items():
            c = self.cases[uid]
            self.assertEqual(int(c["improvable"]), row["gain"] > 0)
            self.assertEqual(int(c["cascade_loss"]), row["cascade_delta"] < 0)
            self.assertEqual(int(c["safe_loss"]), row["safe_delta"] < 0)
            for route in MODES:
                self.assertEqual(float(c[route]), row["scores"][route])
            t = self.traces[uid]
            self.assertEqual(
                int(c["initial_changed"]), "default" not in t["initial_matches"]
            )
            for stage in ("prior", "initial"):
                observed = matched_score(t, stage, row)
                self.assertEqual(
                    float(c[stage + "_score"]) if c[stage + "_score"] else None,
                    observed,
                )
            if not t["liteftp_changed"]:
                self.assertIn("default", t["prior_matches"])
        self.assertEqual(
            [k for k, c in self.cases.items() if int(c["display_zero_loss"])],
            ["beam_6_5"],
        )
        self.assertLess(float(self.cases["beam_6_5"]["safe_delta"]), 0)

    def test_paired_route_records(self):
        seen = set()
        matches = {}
        for decision in rows(OUT / "predictions.jsonl"):
            uid, first = decision["id"], decision["first"]
            self.assertNotIn((uid, first), seen)
            seen.add((uid, first))
            self.assertEqual(decision["holdout"], uid.rsplit("_", 1)[0])
            record = self.data[uid]
            k = record["name"] + "_" + first
            for stage, values in decision["pred"].items():
                self.assertEqual(
                    len(values), len(self.report["design"]["prediction_columns"])
                )
                self.assertTrue(all(0 <= v <= 1 for v in values))
                scores = values[: len(MODES)]
                choice = decision["pick"][stage]
                self.assertEqual(scores[MODES.index(choice)], max(scores))
                if scores[MODES.index(first)] == max(scores):
                    self.assertEqual(choice, first)
                matches.setdefault((k, stage), []).append(record["scores"][choice])
        self.assertEqual(len(seen), 3480)
        for (k, stage), scores in matches.items():
            obj = self.report["studies"][k]
            self.assertEqual(len(scores), obj["n"])
            self.assertAlmostEqual(
                100 * sum(scores) / len(scores),
                obj["stages"][stage]["choose"]["score"],
                places=5,
            )

    def test_report_restrictions(self):
        self.assertEqual(
            self.report["review"]["beam"]["cases"]["recoverable"]["n"], 142
        )
        self.assertEqual(
            self.report["review"]["locomo"]["cases"]["recoverable"]["n"], 79
        )
        for suite in ("beam", "locomo"):
            report = self.report["traces"][suite]
            for stage in ("initial", "prior"):
                subset = report[stage]["all"]
                self.assertEqual(subset["observed"] + subset["unknown"], subset["n"])
                self.assertEqual(
                    subset["up"] + subset["down"] + subset["same"], subset["observed"]
                )
                self.assertLessEqual(
                    subset["possible_net_pp"][0], subset["possible_net_pp"][1]
                )

    def test_trace_prediction_limits(self):
        for suite, expected in (("beam", (167, 325)), ("locomo", (906, 1519))):
            for stage, n in zip(("initial", "prior"), expected, strict=True):
                t = self.report["traces"][suite][stage]
                self.assertEqual(t["all"]["observed"], n)
                for target, bounds in t["mse_reduction_bounds"].items():
                    self.assertEqual(bounds["question"]["all"], [0, 0])
                    for role, values in bounds.items():
                        for low, high in values.values():
                            self.assertLessEqual(low, high)
                        if target == "net_gain" and role != "constant":
                            low, high = values["expanded"]
                            self.assertLessEqual(low, 0)
                            self.assertGreaterEqual(high, 0)
        ref = self.report["traces"]["locomo"]["prior"]
        self.assertGreater(
            ref["mse_reduction_bounds"]["initial_score"]["a_is_refusal"]["all"][0], 0
        )
