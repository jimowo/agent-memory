"""Published metrics have one outcome per mode, including service failures."""

import json
import unittest

from benchmarks.score_five100 import MODES, OUT, explicit, p95, score


class FiveSuiteTests(unittest.TestCase):
    def test_nearest_rank(self):
        self.assertEqual(p95(list(range(20, 0, -1))), 19)

    def test_explicit_abstention(self):
        self.assertTrue(explicit("不知道。没有找到对应的记录。"))
        self.assertTrue(explicit("I don’t know. No evidence."))
        self.assertFalse(explicit(""))
        self.assertFalse(explicit("I don't know why, but the answer is seven."))

    def test_published_counts(self):
        rows = [
            json.loads(line)
            for line in (OUT / "scores.jsonl").read_text(encoding="utf8").splitlines()
        ]
        report = score(rows, json.loads((OUT / "embedding.json").read_bytes()))
        self.assertEqual(report, json.loads((OUT / "summary.json").read_bytes()))
        for group in report.values():
            for m in MODES:
                self.assertLessEqual(group[m]["complete"], group["valid"])
                self.assertLessEqual(group[m]["error"], group[m]["empty"])
                self.assertGreater(group[m]["online_ms"], 0)
                self.assertGreater(group[m]["replay_ms"], 0)
            self.assertEqual(
                group["default"]["complete"], group["enhanced"]["complete"]
            )
            delta = group["default_enhanced"]
            self.assertEqual(
                delta["gain"] - delta["loss"],
                group["enhanced"]["correct"] - group["default"]["correct"],
            )
        self.assertEqual(report["lme"]["enhanced"]["previous"], 485)
        self.assertEqual(report["other"]["n"], 2480)
