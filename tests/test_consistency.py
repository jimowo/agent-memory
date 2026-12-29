import json
import unittest

from memo_field import Field
from memo_field.consistency import ACTOR, BOTH, CHANGE, audit
from tests.test_ask import FakeModels


class Consistency(unittest.TestCase):
    def check_review(self, level, reply, blocked=False):
        trace = {"kept": ["a"], "extra": [], "blocked": blocked}
        final = {"answer": "later", "evidence": ["a"], "citations": ["a"]}
        calls = []

        def chat(stage, data, prompt):
            calls.append((data, prompt))
            return json.dumps(reply), None

        audit(
            level,
            "Did I move?",
            "2024-02-01",
            {
                "a": {"text": "user: planned"},
                "b": {"text": "user: cancelled"},
                "c": {"text": "hidden"},
            },
            ["a", "b"],
            trace,
            "earlier",
            final,
            chat,
        )
        self.assertEqual(set(calls[0][0].refs), {"a", "b"})
        self.assertNotIn("hidden", json.dumps(calls[0][0]))
        prompt = calls[0][1]
        self.assertIn(BOTH, prompt)
        self.assertEqual(ACTOR in prompt, level >= 2)
        self.assertEqual(CHANGE in prompt, level >= 3)
        return final

    def test_protect_and_restore(self):
        reply = {"action": "restore", "proof": {"b": "cancelled"}}
        self.assertEqual(self.check_review(2, reply)["answer"], "later")
        final = self.check_review(3, reply)
        self.assertEqual(final["answer"], "earlier")
        self.assertEqual(final["citations"], ["b"])
        self.assertIn("b", final["evidence"])
        reply.update(action="replace", answer="cancelled")
        self.assertEqual(self.check_review(1, reply)["answer"], "cancelled")
        self.assertEqual(self.check_review(3, reply, True)["answer"], "later")

    def test_bad_proof(self):
        for proof in ({}, {"c": "hidden"}, {"a": "cancelled"}, {"a": None}):
            final = self.check_review(
                3, {"action": "replace", "answer": "bad", "proof": proof}
            )
            self.assertEqual(final["answer"], "later")

    def test_field(self):
        f = Field(":memory:", "u", "space", model_post=FakeModels())
        self.addCleanup(f.db.close)
        f.remember("user: blue")
        for level in (True, 4, -1, "2"):
            with self.assertRaises(ValueError):
                f.ask("my color", audit=level)
        old = f.ask("my color", debug=True)
        self.assertNotIn("audit", old["trace"]["ars"])
        result = f.ask("my color", debug=True, audit=3, track=True)
        self.assertEqual(result["answer"], old["answer"])
        self.assertEqual(result["trace"]["ars"]["audit"], "keep")
        self.assertEqual(
            f.ask_trace(result["call_id"])["requests"][-1]["stage"], "audit"
        )
