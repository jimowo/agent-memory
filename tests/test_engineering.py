"""Small bilingual development fixtures. They are not an independent benchmark."""

import unittest
from datetime import date

from benchmarks.event_probe import Event, compute
from memo_field import Field


class EngineeringTest(unittest.TestCase):
    def test_version_boundary(self):
        f = Field(":memory:", "dev", "release")
        self.addCleanup(f.db.close)
        old = f.remember("构建缓存 build cache path is /v1", key="cache")
        new = f.remember("构建缓存 build cache path is /v2", key="cache", replace=True)
        for query in ["构建缓存", "build cache"]:
            for r in [old, new]:
                hits = f.recall(query, as_of=r["start"])["hits"]
                self.assertEqual([h["id"] for h in hits], [r["id"]])

    def test_event_operands(self):
        def event(obj, day, reported, phase="released", subject="api"):
            return Event(
                subject, obj, phase, date(2026, 1, day), date(2026, 2, reported), obj
            )

        history = [
            event("v2", 9, 1),
            event("v2", 9, 2),
            event("v1", 5, 3, "planned"),
            event("v1", 1, 1, subject="cli"),
        ]
        calls = []

        def lookup(s, p, missing):
            calls.append(missing)
            return [event("v1", 3, 4)]

        def run(op, rows=history, fetch=lookup):
            return compute(op, "api", "released", ["v1", "v2"], rows, fetch)

        self.assertEqual(run("order"), (["v1", "v2"], {"v1": "v1", "v2": "v2"}))
        self.assertEqual(calls, [["v1"]])
        self.assertEqual(run("days")[0], 6)
        self.assertEqual(run("count")[0], 2)
        self.assertIsNone(run("days", history + [event("v2", 10, 5)]))
        self.assertIsNone(run("order", history + [event("v1", 9, 4)]))
        calls.clear()
        self.assertIsNone(run("days", fetch=lambda s, p, m: calls.append(m) or []))
        self.assertEqual(calls, [["v1"], ["v1"]])
