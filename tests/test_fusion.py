import unittest
from importlib.util import find_spec

from memo_field import Field, invoke, schema
from memo_field.fusion import dense_weight, diversify, fuse
from tests.test_ask import FakeModels


class FusionTest(unittest.TestCase):
    def test_route(self):
        for q in (
            "哪里修复 ERR_TIMEOUT",
            "推荐 config.toml 设置",
            "release v1.4.5",
            "0xFF",
        ):
            self.assertLess(dense_weight(q), 1)
        self.assertGreater(dense_weight("推荐哪一个？"), dense_weight("普通问题"))
        self.assertGreater(dense_weight("how many events"), 1)

    def test_limits_and_ties(self):
        self.assertEqual(fuse(["a"], ["b"], 1), ["a", "b"])
        self.assertEqual(fuse(["a"], ["b"], 1.1), ["b", "a"])
        for protect in (False, True):
            result = fuse(range(50), range(50, 100), 1.1, protect)
            self.assertEqual(len(set(result)), 50)
            if protect:
                self.assertTrue(set(range(6)) | set(range(50, 64)) <= set(result))

    def test_complement_preserves_numbers_dates_roles_and_tail(self):
        h = [
            {"date": d, "text": t}
            for d, t in [
                ("a", "user: build 1"),
                ("a", "user: build 1"),
                ("b", "user: build 1"),
                ("a", "assistant: build 1"),
                ("a", "user: build 2"),
                ("a", "user: other"),
            ]
        ]
        order = list(range(6))
        self.assertEqual(diversify(order, h, 4), [0, 2, 3, 4, 1, 5])
        self.assertEqual(diversify(order, h, 6), order)
        self.assertEqual(diversify([0, 1, 0], h, 2), [0, 1, 0])

    def test_options(self):
        f = Field(":memory:", "user", "space")
        self.addCleanup(f.db.close)
        for k in ("fusion", "diversify"):
            self.assertIn(k, schema("ask")["inputSchema"]["properties"])
        with self.assertRaises(ValueError):
            f.ask("hi", fusion="bad")
        with self.assertRaises(ValueError):
            invoke(f, "ask", {"question": "hi", "diversify": "yes"})

    @unittest.skipUnless(find_spec("numpy"), "requires vector extra")
    def test_ask(self):
        f = Field(":memory:", "user", "space", model_post=FakeModels())
        self.addCleanup(f.db.close)
        f.remember("user: blue")
        for mode in (
            "protected",
            "static",
            "protected_static",
            "dynamic",
            "protected_dynamic",
            "equal",
        ):
            trace = invoke(
                f,
                "ask",
                {"question": "color", "debug": True, "fusion": mode, "diversify": True},
            )["trace"]
            self.assertEqual(trace["fusion"], mode)
            self.assertEqual(trace["reranked"], trace["ranking"])
