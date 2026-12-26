import unittest
from unittest.mock import patch

from memo_field.manifests import changes, selectors

from .blind026 import MODES, call
from .judge026 import batches, identity
from .score026 import metrics


class HoldoutTests(unittest.TestCase):
    def test_diff(self):
        self.assertEqual(
            changes([("z", 1, 1), ("a", 1, 2), ("c", None, 1), ("b", 1, None)]),
            ["M\ta", "D\tb", "A\tc"],
        )
        for rows in ([("x", 1, 2), ("x", 3, 4)], [("x\ty", 1, 2)], [("x", None, None)]):
            with self.assertRaises(ValueError):
                changes(rows)

    def test_test_selection(self):
        self.assertEqual(
            selectors([("tests.foo", "T", "setUp"), ("tests.foo", "T", "test_ok")]),
            ["tests.foo.T.test_ok"],
        )
        with self.assertRaises(ValueError):
            selectors([("tests.foo", "T", "test_bad()")])

    def test_blind_batches(self):
        data = {str(i): {"question": str(i // 2)} for i in range(18)}
        groups = list(batches(data))
        self.assertEqual(sum(map(len, groups)), len(data))
        for group in groups:
            self.assertLessEqual(len(group), 5)
            self.assertEqual(len({v["question"] for v in group.values()}), len(group))

    def test_empty_and_disagreement(self):
        x = {
            "id": "q",
            "answer": "Mary Green",
            "type": "bridge",
            "context": {"title": ["A", "B"]},
            "supporting_facts": {"title": ["B"]},
        }
        results = {
            mode: {
                "answer": answer,
                "ids": [1],
                "finish": "length" if not answer else "stop",
                "usage": {"total_tokens": 15},
            }
            for mode, answer in zip(MODES, ["Green", ""], strict=True)
        }
        key = identity("q", "Green")
        with patch("benchmarks.score026.load", return_value=results):
            row = metrics(x, 100, {key: "C"}, {key: "G"})
        self.assertEqual(row["atomic"]["em"], 0)
        self.assertEqual(row["atomic"]["semantic"], 1)
        self.assertEqual(row["atomic"]["checked"], 0)
        self.assertEqual(row["entity_alias"]["grade"], "E")
        self.assertEqual(row["entity_alias"]["length"], 1)

    def test_no_implicit_requests(self):
        with (
            patch("benchmarks.blind026.closerouter.complete") as post,
            self.assertRaises(ValueError),
        ):
            call("absent", "no", "request", False)
        post.assert_not_called()
