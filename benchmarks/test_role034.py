import unittest

from .audit034 import audit
from .role034 import classify
from .run034 import isolated, parent


class RoleTests(unittest.TestCase):
    def test_classes(self):
        q = "How many regional deliveries did I finish?"
        seen = "I finished three local deliveries."
        for t, label in (
            ("I finished 5 regional deliveries.", "support"),
            ("I skipped 5 regional deliveries.", "exclude"),
            ("Regional traffic rose. Local deliveries are on the agenda.", "noise"),
        ):
            self.assertEqual(classify(q, seen, t), label)

    def test_nonadjacent_pair_limitation(self):
        self.assertEqual(
            classify(
                "How many deliveries did I finish across local and regional environments?",
                "I finished three local deliveries.",
                "I finished 5 regional deliveries.",
            ),
            "noise",
        )

    def test_two_way_gate(self):
        report = audit()
        self.assertEqual(report["missed"], ["lme:500"])
        self.assertIn("lost_prior_gain", report["failures"])
        self.assertEqual(report["selected"], "base")

    def test_isolation(self):
        before = parent()
        with self.assertRaises(ValueError), isolated() as (_, _, _, issues, _, tree):
            self.assertEqual(len(issues), 7)
            (tree / "benchmarks/run031.py").write_text(
                "raise RuntimeError", encoding="utf8"
            )
        self.assertFalse(tree.exists())
        self.assertEqual(parent(), before)
