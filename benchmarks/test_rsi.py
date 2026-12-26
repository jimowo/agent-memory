"""Regression checks for the offline RSI policy."""

import json
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from .rsi import POLICY, cycle, evaluate, read_inputs, replay, run


class OfflineRSI(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads(POLICY.read_text(encoding="utf8"))
        self.rows = read_inputs(self.policy)

    def test_historical_counterexample(self):
        report = cycle(self.rows, self.policy)
        self.assertFalse(report["promotion"])
        self.assertEqual(report["provider_calls"], 0)
        self.assertEqual(report["plan"]["target_count"], 15)
        best = report["rounds"][1][1]
        self.assertEqual(best["net"]["semantic"], 1)
        self.assertEqual(best["empty_to_wrong"], [196])
        self.assertEqual(best["status"], "reject")
        self.assertEqual(best["totals"]["calls"], 502)

    def test_feedback_across_rounds(self):
        report = cycle(self.rows, self.policy)
        first, second = report["rounds"]
        info = first[0]["feedback"]
        self.assertEqual(info["added_evidence_and_win"], [469])
        self.assertEqual(info["added_evidence_no_semantic_change"], [118, 196, 211, 320])
        self.assertEqual(info["lost_evidence_and_loss"], [204])
        self.assertEqual(info["loss_without_evidence_drop"], [262])
        for candidate in second:
            self.assertEqual(candidate["feedback"]["repeated_risks"], [196])
            self.assertEqual(candidate["feedback"]["new_risks"], [])
        self.assertEqual(report["plan"]["development_regression_indices"], [196, 204, 262])
        self.assertTrue(report["plan"]["full_replay_required"])
        self.assertTrue(report["plan"]["check_empty_to_wrong"])

    def test_feedback_indices_are_diagnostic_only(self):
        before = cycle(self.rows, self.policy)
        for row in self.rows:
            row["index"] += 1000
        after = cycle(self.rows, self.policy)
        for report in (before, after):
            self.assertEqual(report["next"], "design_new_experiment")
        def decisions(report):
            return [(c["totals"], c["status"], c["reasons"])
                    for rnd in report["rounds"] for c in rnd]
        self.assertEqual(decisions(before), decisions(after))
        self.rows[1]["index"] = self.rows[0]["index"]
        with self.assertRaisesRegex(ValueError, "duplicate feedback"):
            cycle(self.rows, self.policy)

    def test_no_oracle_routing(self):
        original = replay(self.rows, "atomic", "entity_alias")
        swapped = deepcopy(self.rows)
        for r in swapped:
            for k in ("atomic", "entity_alias"):
                for field in ("semantic", "em", "checked", "all"):
                    r[k][field] = 1 - r[k][field]
        actual = replay(swapped, "atomic", "entity_alias")
        self.assertEqual(
            [(t["calls"], t["tokens"]) for t in original],
            [(t["calls"], t["tokens"]) for t in actual],
        )

    def test_budget_and_round_cap(self):
        strict = {
            **self.policy,
            "max_extra_calls_pct": 0,
            "max_extra_tokens_pct": 0,
            "max_rounds": 1,
        }
        candidate = evaluate(self.rows, strict, "entity_alias", "atomic")
        self.assertTrue({"call_budget", "token_budget"} <= set(candidate["reasons"]))
        self.assertEqual(len(cycle(self.rows, strict)["rounds"]), 1)
        with self.assertRaises(ValueError):
            read_inputs({**strict, "sha256_lf": "bad"})

    def test_validation_is_not_promotion(self):
        for r in self.rows:
            r["entity_alias"] = r["atomic"].copy()
        self.assertEqual(
            evaluate(self.rows, self.policy, "entity_alias")["status"], "hold"
        )
        improved = next(
            r
            for r in self.rows
            if not r["atomic"]["semantic"] and not r["atomic"]["length"]
        )
        improved["entity_alias"].update(
            semantic=1, checked=1, em=1, grade="C", second="C"
        )
        result = cycle(self.rows, self.policy)
        self.assertEqual(result["next"], "independent_validation")
        self.assertNotIn("development_regression_indices", result["plan"])
        self.assertFalse(result["promotion"])

    def test_idempotent_journal(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            target = run(Path(tmp))
            self.assertEqual(target, run(Path(tmp)))
            target.write_text("changed", encoding="utf8")
            with self.assertRaises(ValueError):
                run(Path(tmp))
