import json
import unittest
from unittest.mock import Mock
from memo_field import schema
from memo_field.recovery import recover, eligible

NO = "insufficient information"


class RecoveryTest(unittest.TestCase):
    def check(self, text, quote, q="How big is my team?", answer="5", prior=NO):
        return recover(
            q,
            "2026-12-23",
            {"D0:0": {"date": "2026-12-01", "text": text}},
            ["D0:0"],
            prior,
            lambda *_: json.dumps(dict(answer=answer, quotes=[quote])),
        )

    def test_default(self):
        self.assertFalse(
            schema("ask")["inputSchema"]["properties"]["recover"]["default"]
        )
        chat = Mock()
        self.assertEqual(
            recover("How many?", "2026-12-23", {}, [], "3", chat), ("3", [])
        )
        chat.assert_not_called()

    def test_literal(self):
        phrase = "My team has 5 people"
        self.assertEqual(self.check("user: " + phrase, phrase), ("5", ["D0:0"]))
        for text in ["assistant: " + phrase, "user: My team has 6 people"]:
            self.assertEqual(self.check(text, phrase), (NO, []))

    def test_role(self):
        phrase = "As Senior Analyst I lead five people"
        self.assertEqual(
            self.check("user: " + phrase, phrase, "Who do I lead as Project Manager?"),
            (NO, []),
        )

    def test_duration(self):
        self.assertTrue(eligible("How long have I worked?", "3 months and 2 days"))
        self.assertFalse(eligible("How long have I worked?", "3 months"))
        self.assertEqual(
            self.check(
                "user: I worked three months",
                "I worked three months",
                "How long have I worked?",
                "four months",
                "3 months and 2 days",
            ),
            ("3 months and 2 days", []),
        )
