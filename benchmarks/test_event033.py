import json
import unittest
from unittest.mock import patch

from .audit033 import audit
from .event033 import event_match
from .run033 import OUT, isolated, parent


class EventTests(unittest.TestCase):
    def test_completion(self):
        q = "How many exports did I finish across staging and production?"
        seen = "I finished staging exports."
        self.assertTrue(event_match(q, seen, "I finished production exports."))
        for other in (
            "I planned production exports.",
            "I never finished production exports.",
            "I finished staging exports. Production exports were delayed.",
        ):
            self.assertFalse(event_match(q, seen, other))

    def test_number(self):
        self.assertFalse(
            event_match(
                "When did I score 90% on geometry tests?",
                "geometry",
                "I scored 70% on geometry tests.",
            )
        )

    def test_cleanup(self):
        before = parent()
        # Cleanup exercises the real worktree, without requiring private BEAM data.
        issues = json.loads((OUT / "full_lock.json").read_bytes())["issues"]
        with (
            patch("benchmarks.run033.review", return_value=issues),
            self.assertRaises(ValueError),
            isolated() as (_, _, _, cases, _, tree),
        ):
            self.assertEqual(len(cases), 4)
            (tree / "benchmarks/run031.py").write_text(
                "raise RuntimeError", encoding="utf8"
            )
        self.assertFalse(tree.exists())
        self.assertEqual(parent(), before)

    def test_gate(self):
        r = audit()
        self.assertEqual(r["selected"], "base")
        self.assertIn("no_full_win", r["failures"])
