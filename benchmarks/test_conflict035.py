import unittest

from .audit035 import audit
from .conflict035 import reconcile
from .run035 import isolated, parent


class ConflictTests(unittest.TestCase):
    def test_pair(self):
        h = {
            str(i): {"text": text, "date": "2025-03-01"}
            for i, text in enumerate(
                (
                    "user: I attended Python classes.",
                    "assistant: I never attended Python classes.",
                    "user: I never attended Python classes.",
                )
            )
        }
        q = "Have I attended Python classes?"
        self.assertEqual(list(reconcile(q, h, ["0", "1"], False)), ["0", "1"])
        result = reconcile(q, h, ["0", "1"], True)
        self.assertEqual(len(result), 3)
        self.assertEqual(
            {v[1] for v in result.values()}, {v["text"] for v in h.values()}
        )
        self.assertEqual(len(reconcile("Which Python classes?", h, ["0"], True)), 1)

    def test_isolated(self):
        before = parent()
        with self.assertRaises(ValueError), isolated() as (_, _, _, tree):
            (tree / "benchmarks/run031.py").write_text(
                "raise RuntimeError", encoding="utf8"
            )
        self.assertFalse(tree.exists())
        self.assertEqual(parent(), before)

    def test_report(self):
        r = audit()
        self.assertEqual(sum(r["diagnosis"].values()), 20)
        self.assertFalse(r["promotion"])
