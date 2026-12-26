import unittest
from contextlib import redirect_stdout
from io import StringIO

from .audit032 import audit, load
from .run032 import schedule
from .worktree032 import ROOT, check_parent, sandbox


class IsolatedTests(unittest.TestCase):
    def test_corrupted_judge_rejected_and_removed(self):
        before = check_parent()
        with (
            self.assertRaises(ValueError),
            sandbox(load("freeze")["issues"]) as (_, _, _, tree),
        ):
            self.assertNotEqual(tree, ROOT)
            (tree / "benchmarks/run031.py").write_text(
                "raise RuntimeError", encoding="utf8"
            )
        self.assertFalse(tree.exists())
        self.assertEqual(check_parent(), before)

    def test_exception_cleanup(self):
        with (
            self.assertRaisesRegex(RuntimeError, "injected"),
            sandbox(load("freeze")["issues"]) as (_, patch, _, tree),
        ):
            self.assertIn(
                "contexts",
                (tree / "benchmarks/trials031.py").read_text(encoding="utf8"),
            )
            self.assertIn("anchored", patch)
            raise RuntimeError("injected")
        self.assertFalse(tree.exists())

    def test_incomplete_input_before_requests(self):
        with self.assertRaises(ValueError):
            schedule("full", [], load("freeze"), {}, False, 1)

    def test_blind_veto(self):
        with redirect_stdout(StringIO()):
            report = audit()
        self.assertIsNone(report["candidate"])
        self.assertEqual(report["selected"], "base")
        self.assertIn(
            "blind_new_refused", report["failures"]["preserve_confirmed_constraints"]
        )
