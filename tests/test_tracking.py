import json
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

from memo_field import Field, invoke
from memo_field.tracking import Tagged, references
from tests.test_ask import FakeModels


class CitingReader(FakeModels):
    def __call__(self, path, data):
        response = super().__call__(path, data)
        if "messages" in data:
            prompt = data["messages"][0]["content"]
            if prompt.startswith("You are doing a second"):
                response["choices"][0]["message"]["content"] = "D0:0 | green"
            elif prompt.startswith("Verify a proposed correction"):
                response["choices"][0]["message"]["content"] = "ACCEPT"
        return response


class Tracking(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "mem.sqlite"
        self.reader = CitingReader()
        self.f = self.open()

    def open(self, owner="dev", space="prod"):
        f = Field(self.path, owner, space, model_post=self.reader)
        self.addCleanup(f.db.close)
        return f

    def test_empty_opt_in(self):
        result = self.f.ask("empty")
        self.assertNotIn("tracking", result)
        self.assertIsNone(self.f.ask_trace(result["call_id"]))
        result = invoke(self.f, "ask", {"question": "missing", "track": True})
        report = invoke(self.open(), "ask_trace", {"call_id": result["call_id"]})
        self.assertTrue(report["empty"] and report["refused"])
        self.assertTrue(all(not v for v in report["stages"].values()))
        self.assertEqual(report["requests"], [])
        self.assertEqual(self.reader.requests, [])

    def test_indexed_payload(self):
        plain = {"question": "D7:0", "facts": {1: ["D7:0"]}}
        wrapped = Tagged(plain, ["D0:2"])
        self.assertEqual(json.dumps(wrapped), json.dumps(plain))
        self.assertEqual(tuple(references(wrapped)), ("D0:2",))
        self.assertEqual(
            references({"question": "D7:0", "residual": {"D2:2": "D7:0"}}), ["D2:2"]
        )

    @unittest.skipUnless(find_spec("numpy"), "requires vector extra")
    def test_dense_only_late_citation_and_forget(self):
        for owner, space in (("dev", "other"), ("other", "prod")):
            self.open(owner, space).remember("user: zebra confidential")
        ids = [
            self.f.remember(f"user: ultramarine {i}", session=str(i))["id"]
            for i in range(25)
        ]
        result = self.f.ask("How many zebra items?", track=True)
        cid = result["call_id"]
        trace = self.open().ask_trace(cid)
        self.assertEqual(trace, result["tracking"])
        self.assertFalse(trace["empty"])
        self.assertEqual(self.f.explain(cid), [])
        s = trace["stages"]
        self.assertEqual(s["graph"], [])
        self.assertEqual(s["dense"], ids)
        self.assertEqual(s["pool"], ids)
        self.assertEqual(s["reranked"], ids[::-1])
        self.assertEqual(s["ranking"], ids[::-1])
        self.assertNotIn(ids[0], s["initial"])
        self.assertEqual(trace["requests"][0]["ids"], s["initial"])
        self.assertTrue(
            any(
                r["stage"] == "liteftp" and ids[0] in r["ids"]
                for r in trace["requests"]
            )
        )
        self.assertEqual(s["citations"], [ids[0]])
        self.assertEqual(result["answer"], "green")
        self.assertEqual(set(s["injected"]), set(ids))
        self.assertEqual(s["evidence"], result["evidence"])
        self.assertEqual(trace["usage"], result["usage"])
        for value in ("ultramarine", "zebra", "green", "confidential", "D0:0"):
            self.assertNotIn(value, json.dumps(trace))
        self.assertNotIn("confidential", json.dumps(self.reader.requests))
        for other in (self.open("other", "prod"), self.open("dev", "other")):
            self.assertIsNone(other.ask_trace(cid))
        with self.assertRaises(ValueError):
            self.f.outcome(cid, ids[0], True)
        self.f.forget(ids[0])
        self.assertIsNone(self.f.ask_trace(cid))
        self.assertFalse(self.f.rows("select * from qa_trace_refs where call=?", cid))
        self.assertFalse(self.f.rows("pragma foreign_key_check"))

    @unittest.skipUnless(find_spec("numpy"), "requires vector extra")
    def test_dual_path_and_versions(self):
        old = self.f.remember("user: comet orange", key="color")
        new = self.f.remember("user: comet purple", key="color", replace=True)
        separate = self.f.ask("comet", kind="procedure", track=True)["call_id"]
        for stamp, mid in ((old["start"], old["id"]), ("", new["id"])):
            r = self.f.ask("comet", as_of=stamp, track=True)
            stages = r["tracking"]["stages"]
            for stage in ("graph", "dense", "pool", "injected"):
                self.assertEqual(stages[stage], [mid])
        self.f.forget(new["id"])
        self.assertEqual(
            [r["call"] for r in self.f.rows("select call from qa_traces")], [separate]
        )
        self.assertFalse(self.f.rows("select * from qa_trace_refs"))
