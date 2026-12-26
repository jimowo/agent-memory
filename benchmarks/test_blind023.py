"""Offline checks for blind scoring, protocol isolation and tool limits."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .blind023 import MODES
from .locks023 import closure
from .score023 import pins, qa_scores, score, summary
from .trials023 import LOCK, PLAN, chat, trial


class Transfer(unittest.TestCase):
    def test_scoring(self):
        self.assertEqual(score("The Red-Fox!", "redfox"), (1, 1.0))
        self.assertEqual(score("yes indeed", "yes"), (0, 0.0))
        self.assertEqual(score("New York City", "New York"), (0, 0.8))

    def test_pin_parser(self):
        self.assertEqual(pins('["a_b==1.0"]'), ["a-b==1.0"])
        self.assertEqual(pins('["a==1","a==1"]'), ["a==1", "a==1"])
        for text in (
            '["a==1","-r file"]',
            '["--index-url=foo"]',
            '["a==1\\nb==2"]',
            "{}",
        ):
            self.assertFalse(pins(text))

    def test_closure(self):
        p = {"x": ["1", ["y", "z"]], "y": ["1", ["x", "z"]], "z": ["2", []]}
        self.assertEqual(closure(p, "x"), ["x==1", "y==1", "z==2"])

    def test_modes(self):
        calls = []

        def fake(prompt, q, records):
            calls.append((prompt, q, records))
            return '["cache","redis","ignored"]' if prompt == PLAN else '["cart==1"]'

        with patch("benchmarks.trials023.chat", side_effect=fake):
            result = trial(
                (
                    "base_cart",
                    "Lock cart",
                    ["cart depends on cache", "cache version is 1"],
                )
            )
        self.assertEqual(tuple(result), MODES)
        self.assertEqual(len(calls), 8)
        self.assertEqual(calls[0][2], [])
        self.assertEqual(calls[1], (LOCK, "Lock cart", []))
        self.assertEqual(result["ppr"]["follow"], ["cache", "redis"])

    def test_budget_exhaustion(self):
        truncated = {"choices": [{"finish_reason": "length", "message": {}}]}
        with (
            TemporaryDirectory() as folder,
            patch("benchmarks.trials023.BASE", Path(folder)),
            patch(
                "benchmarks.trials023.closerouter.complete", return_value=truncated
            ) as api,
        ):
            (Path(folder) / "chat").mkdir()
            self.assertEqual(chat(PLAN, "task", []), "")
            self.assertEqual(chat(PLAN, "task", []), "")
            api.assert_called_once()
            self.assertEqual(api.call_args.args[0]["max_tokens"], 1200)

    def test_pairing(self):
        x = {
            "id": "a",
            "type": "bridge",
            "context": {"title": ["A", "B"]},
            "supporting_facts": {"title": ["B", "B", "A"]},
            "answer": "Tokyo",
        }
        row = qa_scores(
            x,
            {
                "graph": {"answer": "Osaka", "ids": [0]},
                "ppr": {"answer": "Tokyo", "ids": [0, 1]},
            },
            {"answer": "Tokyo"},
        )
        self.assertEqual(row["graph"]["all"], 0)
        self.assertEqual(row["ppr"]["all"], 1)
        pair = summary([row], ("graph", "ppr"))["paired"]["graph->ppr"]
        self.assertEqual(
            pair, {"gain": ["a"], "loss": [], "new_coverage": 1, "converted": 1}
        )
