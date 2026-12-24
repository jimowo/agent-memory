import json
import unittest

from memo_field import Field, schema
from memo_field.facts import FactIndex, balance, review


class FactsTest(unittest.TestCase):
    def setUp(self):
        self.h = {
            "a": {
                "text": "user: I moved to Berlin. I work remotely.",
                "date": "2025-01-01",
            },
            "b": {"text": "user: I moved to Paris last week.", "date": "2025-02-01"},
            "c": {"text": "assistant: You could move to London.", "date": "2025-03-01"},
        }

    def test_index(self):
        db = FactIndex(self.h)
        self.assertEqual(len(db.rows), 3)
        berlin = db.search("Berlin", [])
        self.assertEqual(db.rows[berlin[0]][3], "I moved to Berlin.")
        self.assertFalse(db.search("Berlin", [], exclude=set(berlin)))
        self.assertFalse(db.search("London", []))
        self.assertTrue(FactIndex(self.h, True).search("London", []))

    def test_supplement(self):
        def run(mode):
            calls = []

            def chat(data, prompt):
                calls.append(data)
                if len(calls) == 1:
                    return '{"missing":"Paris"}'
                return '{"answer":"Paris","support":[2],"reason":"update"}'

            result = review(
                "Where is Berlin?", "2025-02-01", self.h, [], "Berlin", mode, chat
            )
            return result, len(calls)

        self.assertEqual(run("index")[1], 1)
        result, n = run("fill")
        self.assertEqual((n, result[:2]), (2, ("Paris", ["b"])))

    def test_update_requires_newer_source(self):
        def run(old, answer, key):
            def chat(data, prompt):
                source = next(k for k, v in data["records"].items() if key in v[1])
                return json.dumps({"answer": answer, "support": [source]})

            return review(
                "Where have I moved?", "2025-02-01", self.h, [], old, "selective", chat
            )[0]

        self.assertEqual(run("Berlin", "Paris", "Paris"), "Paris")
        self.assertEqual(run("Paris", "Berlin", "Berlin"), "Paris")
        self.assertEqual(run("Berlin", "Rome", "Paris"), "Berlin")

    def test_untrusted_reference(self):
        for value in (
            "{}",
            "null",
            "bad",
            '{"answer":"test","support":[true],"reason":"lookup"}',
            '{"answer":"test","support":[999],"reason":"lookup"}',
        ):
            self.assertEqual(
                review(
                    "Where is Paris?",
                    "2025-02-01",
                    self.h,
                    [],
                    "old",
                    "index",
                    lambda *args, value=value: value,
                )[0],
                "old",
            )

    def test_threshold(self):
        q = "How many points do I need to redeem a gift at Acme?"
        self.h["a"]["text"] = "user: At Acme I need a total of 500 points to redeem it."
        self.h["b"]["text"] = "user: At Acme I now have 320 points."
        self.assertEqual(balance(q, FactIndex(self.h))[0], "180")
        self.h["b"]["text"] = "user: At Other I now have 320 points."
        self.assertIsNone(balance(q, FactIndex(self.h)))

    def test_public_api(self):
        self.assertEqual(
            schema("ask")["inputSchema"]["properties"]["facts"]["default"], "off"
        )
        f = Field(":memory:", "u", "p")
        self.addCleanup(f.db.close)
        with self.assertRaises(ValueError):
            f.ask("where", facts="invalid")
