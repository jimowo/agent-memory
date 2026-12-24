import json
import unittest
from datetime import date

from memo_field import Field, schema
from memo_field.events import calculate, review, route, sources, target


class EventTest(unittest.TestCase):
    def setUp(self):
        self.stamp = "2025-01-20"
        self.ev = {
            "D0:0": ["2025-01-01", "user: I paid $10.50 for tools today"],
            "D1:0": ["2025-01-15", "user: I paid $21 for books today"],
        }
        self.h = {k: {"date": d, "text": t} for k, (d, t) in self.ev.items()}
        self.rows = [
            {
                "subject": "I",
                "object": obj,
                "phase": "paid",
                "date": d,
                "value": v,
                "source": k,
                "quote": t[6:],
            }
            for (k, (d, t)), obj, v in zip(
                self.ev.items(), ["tools", "books"], ["10.50", "21"], strict=True
            )
        ]
        self.plan = {"events": self.rows, "op": "sum", "unit": "USD"}

    def calc(self, op):
        return calculate(dict(self.plan, op=op), self.ev, op, None)

    def test_operators(self):
        for op, value in [
            ("sum", "31.50 USD"),
            ("count", "2"),
            ("weeks", "2 weeks"),
            ("days", "14 days"),
            ("order", "tools, books"),
        ]:
            self.rows.reverse()
            self.assertEqual(self.calc(op), value)
        self.rows[0]["object"] = self.rows[1]["object"]
        self.assertIsNone(self.calc("count"))

    def test_date_grounding(self):
        self.assertEqual(target("last monday", self.stamp), date(2025, 1, 13))
        self.assertEqual(target("two weeks ago", self.stamp), date(2025, 1, 6))
        self.assertEqual(route("How many weeks passed?", self.stamp), "weeks")
        self.rows[0]["date"] = "2025-01-02"
        self.assertIsNone(self.calc("order"))
        self.rows[0]["value"] = "100"
        self.assertIsNone(self.calc("sum"))

    def test_scope(self):
        self.h["D2:0"] = {"date": self.stamp, "text": "assistant: pay for more books"}
        self.assertEqual(
            list(sources("books", self.stamp, self.h, ["D0:0"], True)), ["D0:0", "D1:0"]
        )
        self.assertEqual(
            list(sources("books", self.stamp, self.h, ["D0:0"], False)), ["D0:0"]
        )

    def test_failure_and_acceptance(self):
        def check(raw, verdict="YES", mode="cross"):
            replies = iter([raw, verdict])
            return review(
                "How much did I pay?",
                self.stamp,
                self.h,
                list(self.h),
                "unknown",
                mode,
                lambda *args: next(replies),
            )

        for bad in [
            "{}",
            "bad",
            "null",
            "[]",
            json.dumps({"op": "sum", "events": [None]}),
        ]:
            self.assertEqual(check(bad)[0], "unknown")
        self.assertEqual(check(json.dumps(self.plan), "NO")[0], "unknown")
        self.assertEqual(check(json.dumps(self.plan), mode="events")[0], "unknown")
        self.assertEqual(check(json.dumps(self.plan))[:2], ("31.50 USD", list(self.h)))
        self.rows[0]["quote"] = "I paid for expensive travel"
        self.assertEqual(check(json.dumps(self.plan))[0], "unknown")

    def test_surface(self):
        self.assertIn("events", schema("ask")["inputSchema"]["properties"])
        f = Field(":memory:", "dev", "test")
        self.addCleanup(f.db.close)
        with self.assertRaises(ValueError):
            f.ask("test", events="bogus")

    def test_guarded_durations(self):
        def trial(old, question):
            answers = iter([json.dumps(dict(self.plan, op="weeks")), "NO"])
            return review(
                question,
                self.stamp,
                self.h,
                list(self.h),
                old,
                "guarded",
                lambda *args: next(answers),
            )

        question = "How many weeks between tools and books?"
        self.assertEqual(trial("6 weeks", question)[0], "2 weeks")
        self.assertEqual(trial("2", question)[0], "2")
        self.assertEqual(
            trial("6 weeks", "How many weeks between tools and travel?")[0], "6 weeks"
        )

    def test_guarded_count_requires_all_sources(self):
        def trial(old):
            full = dict(self.plan, op="count")
            narrow = dict(full, events=self.rows[:1])
            answers = iter([json.dumps(full), "YES", json.dumps(narrow), "NO"])
            return review(
                "How many purchases?",
                self.stamp,
                self.h,
                ["D0:0"],
                old,
                "guarded",
                lambda *args: next(answers),
            )

        self.assertEqual(trial("1")[0], "2")
        self.assertEqual(trial("3")[0], "3")

    def test_duplicate_operand(self):
        self.rows.append(self.rows[0])
        self.assertIsNone(self.calc("sum"))

    def test_anchor_and_literal_answer(self):
        plan = dict(self.plan, op="lookup", events=self.rows[:1])
        self.assertEqual(calculate(plan, self.ev, "lookup", date(2025, 1, 1)), "tools")
        self.assertIsNone(calculate(plan, self.ev, "lookup", date(2025, 1, 5)))
        self.rows[0]["object"] = "unknown"
        self.assertIsNone(calculate(plan, self.ev, "lookup", date(2025, 1, 1)))
