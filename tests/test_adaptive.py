import unittest
from dataclasses import replace
from datetime import date, timedelta
from importlib.util import find_spec

from memo_field import Field, Observation, RankPolicy
from memo_field.adaptive import classify
from tests.test_ask import FakeModels

DAY = date(2026, 12, 26)
Q = "How many cars did I buy?"


def frozen(n=8, task="multi", value=1, **options):
    return RankPolicy((Observation(task, DAY, value),) * n, DAY, **options)


class TestAdaptive(unittest.TestCase):
    def setUp(self):
        self.order = list(range(16))
        self.history = {k: {"text": "user: memory"} for k in self.order}

    def plan(self, p, q=Q, cold=()):
        return p.propose(q, self.order, [10], [10, 11, 12], self.history, 10, cold=cold)

    def test_router(self):
        self.assertEqual(classify(Q), "multi")
        self.assertEqual(classify("How many days since my vacation?"), "time")
        self.assertEqual(classify("Could you suggest a novel?"), "preference")
        self.assertEqual(classify("Where was I born?"), "other")

    def test_confidence_and_cold(self):
        p = frozen(explore=0)
        order, depth, d = self.plan(p)
        self.assertEqual((order[9], depth, d["action"]), (11, 10, "protect"))
        self.assertEqual(self.order, list(range(16)))
        self.assertEqual(self.plan(p, cold={11})[0][9], 12)
        self.assertEqual(self.plan(p, cold={9})[0], self.order)
        self.assertEqual(self.plan(frozen(n=4, explore=1))[2]["action"], "cold")
        mixed = replace(p, observations=p.observations + frozen(value=-1).observations)
        self.assertEqual(self.plan(mixed)[2]["action"], "keep")
        self.assertEqual(self.plan(p, "When did I travel?")[2]["mass"], 0)
        self.assertEqual(
            self.plan(replace(p, as_of=DAY + timedelta(days=90)))[2]["mass"], 4
        )
        self.assertEqual(
            self.plan(replace(p, as_of=DAY - timedelta(days=1)))[2]["mass"], 0
        )
        self.assertEqual(
            self.plan(replace(p, as_of=DAY + timedelta(days=90)))[0], self.order
        )

    def test_bounded_exploration(self):
        p = frozen(explore=1)
        r = self.plan(p, cold={10, 11})
        self.assertEqual(r, self.plan(p, cold={10, 11}))
        self.assertIn(r[0][9], (12, 13))
        self.assertEqual(r[2]["probability"], 0.5)
        self.assertEqual(sorted(r[0]), self.order)
        for kwargs in ({"half_life": 0}, {"explore": 1.1}, {"warmup_days": -1}):
            with self.assertRaises(ValueError):
                frozen(**kwargs)
        with self.assertRaises(ValueError):
            Observation("multi", DAY, 2)

    def test_preference_keeps_user_turns(self):
        for k in (1, 3, 5, 7, 8):
            self.history[k]["text"] = "assistant: note"
        p = frozen(n=24, task="preference", value=0, explore=0)
        order, size, d = self.plan(p, "Can you recommend lunch?")
        self.assertEqual((size, d["action"]), (8, "trim"))
        self.assertEqual(order[:size], [0, 1, 2, 3, 4, 5, 6, 9])
        self.assertEqual(sorted(order), self.order)
        self.assertEqual(
            self.plan(p, "Can you recommend lunch?", cold={8})[0], self.order
        )

    @unittest.skipUnless(find_spec("numpy"), "needs numpy")
    def test_field_shadow_apply_isolation(self):
        fake = FakeModels()
        f = Field(":memory:", "me", "a", model_post=fake)
        self.addCleanup(f.db.close)
        for i in range(30):
            f.remember(f"user: zebra {i}", session=str(i))
        baseline = f.ask(Q, track=True)
        f.rank_policy = frozen(explore=1)
        self.assertEqual(f.ask(Q)["ranking_trial"]["action"], "cold")
        f.rank_policy = replace(f.rank_policy, warmup_days=0)
        shadow = f.ask(Q, track=True)
        trial = shadow["ranking_trial"]
        self.assertEqual(baseline["tracking"]["stages"], shadow["tracking"]["stages"])
        self.assertEqual(baseline["usage"], shadow["usage"])
        self.assertNotEqual(trial["original"], trial["candidate"])
        f.apply_ranking = True
        active = f.ask(Q, track=True)
        self.assertEqual(active["tracking"]["stages"]["ranking"], trial["candidate"])
        self.assertEqual(
            active["tracking"]["stages"]["initial"], trial["candidate"][:20]
        )
        f.apply_ranking = False
        self.assertEqual(
            baseline["tracking"]["stages"], f.ask(Q, track=True)["tracking"]["stages"]
        )
        with self.assertRaises(ValueError):
            Field(":memory:", "me", "x", apply_ranking=True)
