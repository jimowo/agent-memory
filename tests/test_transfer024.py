import unittest

from memo_field import Field
from memo_field.atomic import extract
from memo_field.mcp import invoke


class Transfer024(unittest.TestCase):
    def setUp(self):
        self.f = Field(":memory:", "dev", "main")
        self.addCleanup(self.f.db.close)

    def test_offsets(self):
        text = "主机：部署在上海。负责人是王一；当前版本 1.2.3。"
        spans = list(extract(text))
        self.assertEqual(len(spans), 3)
        for title, clause, lo, hi in spans:
            self.assertEqual(title, "主机")
            self.assertEqual(text[lo:hi], clause)

    def test_bridge(self):
        f = self.f
        f.remember("Aurora: It is a multiplayer game. Created by Morgan Reed.")
        other = f.remember("Morgan Reed: Born in Paris. Plays tennis.")
        for i in range(10):
            f.remember(f"Series {i}: Aurora multiplayer game series {i}.")
        hits = f.recall("Aurora multiplayer game birthplace", mode="atomic", limit=2)[
            "hits"
        ]
        self.assertIn(other["id"], [h["id"] for h in hits])
        f.forget(other["id"])
        self.assertNotIn(
            other["id"],
            [
                h["id"]
                for h in f.recall("Aurora multiplayer game birthplace", mode="atomic")[
                    "hits"
                ]
            ],
        )

    def test_adaptive(self):
        f = self.f
        for fact in (
            "root version is 1",
            "root depends on dep_a",
            "dep-a version is 2",
            "dep-a depends on root",
        ):
            f.remember(fact)
        res = invoke(f, "dependencies", {"root": "Root"})
        self.assertFalse(res["unresolved"])
        self.assertEqual(len(res["hits"]), 4)
        self.assertEqual(f.dependencies("root", budget=2)["unresolved"], ["dep-a"])
        self.assertEqual(f.dependencies("missing")["unresolved"], ["missing"])
        f.remember("dep-a version is 3")
        self.assertEqual(f.dependencies("root")["unresolved"], ["dep-a"])

    def test_history(self):
        f = self.f
        old = f.remember("core version is 1", key="core")
        at = f.db.execute(
            "select start from memories where id=?", (old["id"],)
        ).fetchone()[0]
        f.remember("core version is 2", key="core", replace=True)
        self.assertEqual(f.dependencies("core", as_of=at)["hits"][0]["id"], old["id"])
        self.assertEqual(f.dependencies("core")["hits"][0]["body"], "core version is 2")

    def test_wrapper(self):
        raw = '{"content":["foo==1.0"]}'
        self.assertEqual(invoke(self.f, "validate_lock", {"raw": raw}), ["foo==1.0"])
        with self.assertRaises(ValueError):
            self.f.validate_lock(raw, False)
        for invalid in (
            '{"content":["foo==1"],"content":["foo==2"]}',
            '["foo==1","FOO==2"]',
            '["a==1;command"]',
            '{"pins":["foo==1"],"ignore":true}',
            '["foo==1"',
            "[]",
        ):
            with self.assertRaises(ValueError):
                self.f.validate_lock(invalid)
