import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from .scheduler031 import Budget, Pause, Scheduler, select
from .trials031 import ADD, ARMS, BASE, TRIM, contexts

PAYLOAD = {"messages": [], "max_tokens": 10}


def ok(_):
    return {
        "usage": {"total_tokens": 20},
        "choices": [{"message": {"content": "1"}, "finish_reason": "stop"}],
    }


def sample(tokens, ms, score=1):
    return {
        "tokens": tokens,
        "ms": ms,
        "score": score,
        "wrong": not score,
        "refused": False,
        "invalid": False,
        "changed": True,
    }


class Tests(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path = Path(t.name) / "checkpoint.sqlite"

    def make(self, **kw):
        s = Scheduler(self.path, {"id": "snapshot"}, Budget(**kw))
        self.addCleanup(s.close)
        return s

    def test_restart(self):
        s = self.make()
        answer = s.request("reader", PAYLOAD, ok, True)
        s.close()
        other = self.make()
        self.assertEqual(answer, other.request("reader", PAYLOAD, None, False))
        self.assertEqual(
            other.db.execute("select count(*) from attempts").fetchone()[0], 1
        )
        with self.assertRaises(ValueError):
            Scheduler(self.path, {"id": "drift"})

    def test_atomic_limits(self):
        s = self.make(calls=2)
        out = s.execute(
            [range(20)], lambda i: s.request("reader", dict(PAYLOAD, i=i), ok, True)
        )
        self.assertEqual(out["status"], "paused")
        self.assertIsNone(out["winner"])
        self.assertEqual(s.db.execute("select count(*) from attempts").fetchone()[0], 2)

    def test_cost_and_timeout(self):
        s = self.make(tokens=523)
        with self.assertRaises(Pause):
            s.request("reader", PAYLOAD, ok, True)
        self.assertEqual(s.db.execute("select count(*) from attempts").fetchone()[0], 0)
        s.deadline = 0
        self.assertIsNone(
            s.execute([[0]], lambda _: s.request("reader", PAYLOAD, ok, True))["winner"]
        )

    def test_orphan(self):
        from .experiment_store import digest

        s = self.make()
        job = digest(["reader", PAYLOAD])
        idx, _ = s.reserve(job, "reader", 524, True)
        with self.assertRaises(Pause):
            s.request("reader", PAYLOAD, ok, True)
        s.abandon(idx)
        s.request("reader", PAYLOAD, ok, True)
        self.assertEqual(
            s.db.execute("select sum(charge) from attempts").fetchone()[0], 544
        )

    def test_failure_falls_back(self):
        s = self.make()

        def fail(_):
            raise OSError

        result = s.execute(
            [[0], [1]], lambda _: s.request("reader", PAYLOAD, fail, True)
        )
        self.assertEqual(
            (result["status"], result["selected"], result["winner"]),
            ("failed", "base", None),
        )
        self.assertEqual(s.db.execute("select count(*) from attempts").fetchone()[0], 2)

    def test_pareto(self):
        r = {
            "id": "one",
            BASE: sample(100, 100),
            ADD: sample(102, 40),
            TRIM: sample(80, 110),
        }
        m = select([r], ARMS, ["one"])
        self.assertEqual(m["front"], list(ARMS))
        self.assertEqual(m["winner"], TRIM)
        r[TRIM] = sample(80, 80, 0)
        r[ADD] = sample(106, 60)
        self.assertEqual(select([r], ARMS, ["one"])["front"], [BASE])
        self.assertIsNone(select([r], ARMS, ["one", "two"])["winner"])
        r[ADD]["ms"] = None
        self.assertIsNone(select([r], ARMS, ["one"])["winner"])

    def test_append_only(self):
        h = {
            "D0:0": {"text": "user: purchased one", "date": "2026-02-12"},
            "D1:0": {"text": "user: two guitars", "date": "2026-02-15"},
        }
        c = contexts("How many guitars did I purchase?", h, list(h), 1)
        self.assertEqual(list(c[ADD]), list(h))
        self.assertEqual(c[BASE], c[TRIM])

    def test_constraints(self):
        value = (
            "assistant: Try this. " + ("Generic advice. " * 40) + "Must avoid peanuts."
        )
        h = {
            f"D0:{i}": {"text": v, "date": "2026-02-13"}
            for i, v in enumerate(
                ["user: one"] * 3 + [value, "user: Yes, perfect.", value]
            )
        }
        c = contexts("Can you recommend a snack?", h, list(h), 6)
        self.assertEqual(c[BASE], c[ADD])
        self.assertEqual(c[TRIM]["D0:3"][1], value)
        self.assertIn("Must avoid peanuts.", c[TRIM]["D0:5"][1])
        self.assertNotIn("Generic", c[TRIM]["D0:5"][1])
