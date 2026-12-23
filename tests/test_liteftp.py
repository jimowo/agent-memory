import unittest
from unittest.mock import Mock, patch

from memo_field.liteftp import close_router, refine


class LiteFTPTest(unittest.TestCase):
    history = {
        "D0:0": {"date": "2026-01-01", "text": "user: I like hiking"},
        "D1:0": {"date": "2026-01-02", "text": "user: I own two bikes"},
    }

    def run_review(
        self,
        chat,
        question="How many bikes do I own?",
        prior="insufficient information",
    ):
        return refine(
            question,
            "2026-01-03",
            self.history,
            list(self.history),
            ["D0:0"],
            prior,
            chat=chat,
        )

    def test_no_model_for_untriggered_question(self):
        chat = Mock()
        self.assertEqual(
            self.run_review(chat, "What do I like?", "hiking")["answer"], "hiking"
        )
        chat.assert_not_called()

    def test_residual_search_and_audit(self):
        chat = Mock(side_effect=["D1:0,D9:0", "D1:0 | two", "ACCEPT"])
        result = self.run_review(chat)
        self.assertEqual(result["extra"], ["D1:0"])
        self.assertEqual(result["citations"], ["D1:0"])
        self.assertEqual(result["answer"], "two")
        self.assertEqual(chat.call_count, 3)

    def test_reject_unsupported_changes(self):
        for replies in (
            ["NONE", "D9:9 | six"],
            ["NONE", "D1:0 | zero", "UNKNOWN"],
            ["NONE", "D1:0 | three", "KEEP"],
        ):
            result = self.run_review(Mock(side_effect=replies))
            self.assertEqual(result["answer"], "insufficient information")
            self.assertEqual(result["citations"], [])

    def test_top30(self):
        history = {f"D{i}:0": self.history["D0:0"] for i in range(50)}
        result = refine(
            "How many bikes?",
            "2026-01-03",
            history,
            list(history),
            list(history)[:10],
            "two",
            chat=Mock(return_value="KEEP"),
        )
        self.assertEqual(result["evidence"], list(history)[:30])
        self.assertFalse(result["scan"])

    def test_preference_requires_user_source(self):
        history = {"D0:0": {"text": "assistant: Try hiking", "date": "2026-01-01"}}
        result = refine(
            "Could you recommend a hobby?",
            "2026-01-03",
            history,
            list(history),
            list(history),
            "unknown",
            chat=Mock(return_value="D0:0 | hiking"),
        )
        self.assertEqual(result["answer"], "unknown")

    def test_invalid_rank_fails_before_chat(self):
        chat = Mock()
        with self.assertRaises(ValueError):
            refine(
                "Why?", "2026-01-03", self.history, ["D9:0"], [], "unknown", chat=chat
            )
        chat.assert_not_called()

    @patch("memo_field.closerouter.complete")
    def test_explicit_provider(self, complete):
        complete.return_value = {
            "choices": [{"message": {"content": " KEEP "}, "finish_reason": "stop"}]
        }
        self.assertEqual(close_router({"question": "What?"}, "review"), "KEEP")
        self.assertEqual(complete.call_args.args[0]["messages"][0]["content"], "review")
