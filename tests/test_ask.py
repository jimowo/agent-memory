import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from memo_field import Field, invoke, schema, serve
from memo_field.qa import EMBED_PATH, RANK_PATH, protected


class FakeModels:
    def __init__(self):
        self.requests = []

    def __call__(self, path, data):
        self.requests.append((path, data))
        if path == EMBED_PATH:
            return {
                "data": [
                    {"index": i, "embedding": [1.0] + [0.0] * 511}
                    for i in range(len(data["input"]))
                ]
            }
        if path == RANK_PATH:
            return {
                "results": [
                    {"index": i, "relevance_score": i}
                    for i in range(len(data["documents"]))
                ]
            }
        prompt = data["messages"][0]["content"]
        reply = "blue"
        for prefix, value in [
            ("Classify", "N"),
            ("Identify possible", "NONE"),
            ("Treat history", "0"),
            ("Treat all supplied", "KEEP"),
            ("You are doing", "KEEP"),
            ("You are a recall", "NONE"),
        ]:
            if prompt.startswith(prefix):
                reply = value
        return {"choices": [{"finish_reason": "stop", "message": {"content": reply}}]}


class AskTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakeModels()
        self.field = Field(":memory:", "test", "demo", model_post=self.fake)
        self.addCleanup(self.field.db.close)

    def test_empty_and_schema(self):
        self.assertTrue(invoke(self.field, "ask", {"question": "my color"})["refused"])
        self.assertEqual(self.fake.requests, [])
        self.assertEqual(schema("ask")["inputSchema"]["required"], ["question"])
        with self.assertRaises(ValueError):
            invoke(self.field, "ask", {"question": "color", "debug": 1})

    def test_no_implicit_network(self):
        self.field.model_post = None
        self.field.remember("user: blue")
        with patch.dict(os.environ, MEMO_ENABLE_ASK=""):
            with self.assertRaisesRegex(ValueError, "MEMO_ENABLE_ASK"):
                self.field.ask("color")

    def test_protected(self):
        graph = list(range(50))
        dense = list(range(30)) + list(range(50, 70))
        pool = protected(graph, dense)
        self.assertEqual(len(pool), 50)
        self.assertEqual(pool[:30], list(range(30)))
        self.assertTrue(set(range(50, 64)) <= set(pool))
        self.assertTrue(set(range(30, 36)) <= set(pool))

    def test_cli(self):
        raw = subprocess.check_output(
            [
                sys.executable,
                "-m",
                "memo_field",
                "--db",
                ":memory:",
                "ask",
                json.dumps({"question": "color"}),
            ],
            encoding="utf8",
        )
        self.assertTrue(json.loads(raw)["refused"])


@unittest.skipUnless(find_spec("numpy"), "requires vector extra")
class ModelAskTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakeModels()
        self.field = Field(":memory:", "test", "demo", model_post=self.fake)
        self.addCleanup(self.field.db.close)

    def test_pipeline(self):
        for i in range(25):
            self.field.remember(f"user: blue color {i}", session=str(i))
        result = self.field.ask("How many blue items?", debug=True)
        self.assertEqual(result["answer"], "blue")
        self.assertEqual(len(result["trace"]["initial"]), 20)
        self.assertEqual(result["trace"]["ranking"], result["trace"]["pool"][::-1])
        self.assertEqual(len(result["evidence"]), 25)
        self.assertTrue(
            any("You are doing a second" in str(x) for x in self.fake.requests)
        )
        json.dumps(result)

    def test_vector_reuse_and_forget(self):
        m = self.field.remember("user: blue color")
        self.field.ask("color")
        self.field.ask("color")
        inputs = [
            data["input"] for path, data in self.fake.requests if path == EMBED_PATH
        ]
        self.assertEqual(inputs, [["user: blue color", "color"], ["color"]])
        self.field.forget(m["id"])
        self.assertEqual(self.field.rows("select * from qa_vectors"), [])

    def test_mcp(self):
        self.field.remember("user: color blue")
        req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "ask", "arguments": {"question": "color"}},
        }
        with (
            patch("sys.stdin", io.StringIO(json.dumps(req))),
            patch("sys.stdout", new_callable=io.StringIO) as stream,
        ):
            serve(self.field)
        result = json.loads(stream.getvalue())["result"]
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["answer"], "blue")

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "db.sqlite"
            for owner, space in [("other", "demo"), ("test", "other")]:
                f = Field(path, owner, space)
                f.remember("user: secret")
                f.db.close()
            f = Field(path, "test", "demo", model_post=self.fake)
            try:
                old = f.remember("user: color blue", key="color")
                f.remember("user: future", key="color", replace=True)
                f.remember("user: pending", key="color")
                result = f.ask("color", as_of=old["start"])
                self.assertEqual(result["evidence"], [old["id"]])
                for text in ("secret", "pending", "future"):
                    self.assertNotIn(text, str(self.fake.requests))
                f.forget(old["id"])
                self.assertTrue(f.ask("color")["refused"])
            finally:
                f.db.close()

    def test_budget_and_malformed_response(self):
        self.field.remember("user: color blue")
        with self.assertRaisesRegex(ValueError, "budget"):
            self.field.ask("color", max_requests=1)
        self.assertEqual(len(self.fake.requests), 1)
        self.field.model_post = lambda path, data: {"data": []}
        with self.assertRaisesRegex(ValueError, "embedding"):
            self.field.ask("color")
