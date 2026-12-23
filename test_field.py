import json
import os
import io
from contextlib import redirect_stdout
from bench_locomo import evaluate
import importlib.util
from unittest.mock import patch
from bench_longmemeval import local_answer, retrieve
import subprocess
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from memo_field import Field, SCHEMA, invoke
from graph import event_day
from reader import answer, token_f1


class Tests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ,{f"MEMO_{name}_MODEL":"" for name in
                                    ("WRITE","EMBED","RERANK","QA","JUDGE")})
        env.start()
        self.addCleanup(env.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/"test.sqlite"
        self.f = self.open()

    def open(self,user="a",space="b"):
        f = Field(self.path,user,space)
        self.addCleanup(f.db.close)
        return f

    def test_versions(self):
        f = self.f
        a = f.remember("vLLM 0.9","version")
        b = f.remember("vLLM 0.17","version")
        c = f.remember("vLLM 0.18","version")
        self.assertEqual(len(f.conflicts()),2)
        self.assertFalse(f.recall("0.17")["hits"])
        active = f.resolve(b["id"],True)
        with self.assertRaises(ValueError):
            f.resolve(c["id"],True)
        self.assertEqual(f.recall("vllm",as_of=a["start"])["hits"][0]["id"],a["id"])
        self.assertEqual(f.recall("vllm",as_of=active["start"])["hits"][0]["id"],b["id"])
        self.assertEqual(len(f.timeline("version")),3)

    def test_enriched_context(self):
        f = self.f
        a = f.remember("Lin: Where is the observatory?",session="demo",key="question")
        b = f.remember("Ann: I live in Rome.",session="demo",enrich="rules")
        data = f.profile(b["id"])
        self.assertEqual(data["context"],a["id"])
        self.assertEqual(data["annotations"]["facts"][0]["subject"],"Ann")
        self.assertIn("observatory",data["annotations"]["keys"])
        self.assertIn("Ann live in Rome.",data["annotations"]["keys"])
        with self.assertRaises(ValueError):
            self.open(space="other").profile(b["id"])
        f.remember("Lin: New question",session="demo",key="question",replace=True)
        self.assertIsNone(f.profile(b["id"])["annotations"])
        self.assertFalse(f.recall("observatory",mode="enriched")["hits"])
        f.forget(a["id"])
        self.assertEqual(f.rows("SELECT * FROM search05"),[])
        self.assertIsNone(f.profile(b["id"],rebuild="rules")["context"])
        self.assertEqual(len(f.rows("SELECT * FROM search05")),1)
        f.forget(b["id"])
        self.assertFalse(f.rows("SELECT * FROM views05"))

    def test_rules_zh(self):
        f = self.f
        a = f.remember("小明：我使用昇腾。",enrich="rules")
        facts = f.profile(a["id"])["annotations"]["facts"]
        self.assertEqual(facts[0]["subject"],"小明")
        self.assertEqual(facts[0]["quote"],"我使用昇腾。")
        b = f.remember("Paris is beautiful.",enrich="rules")
        self.assertEqual(f.profile(b["id"])["annotations"]["facts"][0]["subject"],"Paris")

    def test_model_failure_atomic(self):
        f = self.f
        original = f.remember("stable",key="v")
        with self.assertRaises(ValueError):
            f.remember("changed",key="v",enrich="llm",replace=True)
        payload = dict(facts=[dict(subject="X",predicate="is",object="Y",quote="invented")],
                       summary="test",keys=[])
        with patch("enrichment.chat",return_value=json.dumps(payload)):
            with self.assertRaises(ValueError):
                f.remember("changed",key="v",enrich="llm",replace=True)
        self.assertEqual(f.timeline("v"),[original])

    def test_local_model_adapters(self):
        os.environ.update(MEMO_WRITE_MODEL="writer",MEMO_EMBED_MODEL="embed",MEMO_RERANK_MODEL="rank")
        def respond(path,data,port):
            if path=="/v1/chat/completions":
                payload = dict(facts=[],keys=["cosmonaut"],summary="crew")
                return {"choices":[{"message":{"content":json.dumps(payload)}}]}
            if path=="/v1/embeddings":
                return {"data":[{"embedding":[3,4]}]}
            self.assertEqual(path,"/v1/rerank")
            return {"results":[{"index":i,"relevance_score":i} for i in range(len(data["documents"]))]}
        with patch("enrichment.post",side_effect=respond):
            a = self.f.remember("flight",enrich="llm")
            self.f.remember("launch",enrich="llm")
            self.assertFalse(self.f.recall("cosmonaut")["hits"])
            hits = self.f.recall("cosmonaut",mode="enriched")["hits"]
            self.assertEqual([h["score"] for h in hits],[1,0])
            self.assertEqual(self.f.profile(a["id"])["annotations"]["writer"],"writer")

    def test_judge_separation(self):
        samples = [{"conversation":{"session_1":[
            {"dia_id":"D1:1","speaker":"Ann","text":"I live in Rome."}]},
            "qa":[{"question":"Where does Ann live?","category":4,
                   "answer":"REFERENCE_ONLY","evidence":["D1:1"]}]}]
        def mock_chat(role,instruction,data):
            if role=="QA":
                self.assertNotIn("REFERENCE_ONLY",json.dumps(data))
                self.assertEqual(data["evidence"][0]["text"],"Ann: I live in Rome.")
                return "Rome"
            self.assertEqual(role,"JUDGE")
            self.assertEqual(data["reference"],"REFERENCE_ONLY")
            return "0"
        output = io.StringIO()
        with patch("bench_locomo.chat",side_effect=mock_chat),redirect_stdout(io.StringIO()):
            evaluate(samples,qa_model=True,judge=True,output=output)
        self.assertEqual([json.loads(x)["verdict"] for x in output.getvalue().splitlines()],["0","0"])

    def test_episode_revision(self):
        f = self.f
        a = f.remember("Atlas turbine inspection",session="a")
        b = f.remember("Atlas turbine repair",session="b")
        f.remember("Another detail",session="b")
        self.open(space="private").remember("Atlas turbine leak",session="c")
        event = f.episode(a["id"])
        self.assertEqual(len(event["related"]),1)
        self.assertEqual(len(event["related"][0]["members"]),2)
        self.assertFalse(f.episode(a["id"],as_of=a["start"])["related"])
        self.open().forget(b["id"])
        self.assertFalse(f.episode(a["id"])["related"])

    def test_field_feedback_and_time(self):
        f = self.f
        a = f.remember("indigo compressor",session="a",reference_date="2025-01-01")
        b = f.remember("compressor service",session="b",reference_date="2025-01-02")
        c = f.remember("compressor status",session="c",reference_date="2026-01-02")
        f.remember("compressor replacement",session="d",kind="gotcha")
        result = f.recall("indigo",mode="field",kind="fact")
        scores = {h["id"]:h["score"] for h in result["hits"]}
        self.assertEqual(len(scores),3)
        self.assertGreater(scores[b["id"]],scores[c["id"]])
        f.outcome(result["call_id"],b["id"],True)
        after = f.recall("indigo",mode="field",kind="fact")
        self.assertGreater(after["hits"][1]["score"],scores[b["id"]])
        self.assertEqual(len(f.recall("indigo",as_of=a["start"],mode="field")["hits"]),1)

    @unittest.skipUnless(importlib.util.find_spec("numpy"),"optional numpy")
    def test_vector(self):
        self.f.remember("Technical support")
        self.assertEqual(len(self.f.recall("technical",mode="vector")["hits"]),1)
        self.assertFalse(self.f.recall("unrelated",mode="vector")["hits"])

    def test_long_adapter(self):
        ids,hits = retrieve({"question":"Where is Delta?", "haystack_dates":["2024/03/02"],
                "haystack_sessions":[[{"role":"user","content":"Delta is in Rome."}]],
                "haystack_session_ids":["answer_123"]},"field")
        self.assertEqual(ids,["answer_123"])
        self.assertEqual(hits[0]["source"],"0")
        with patch("bench_longmemeval.closerouter.complete") as client:
            client.return_value = {"choices":[{"message":{"content":"Rome"}}]}
            self.assertEqual(local_answer("test",8000,"Where?",hits),"Rome")
            self.assertNotIn("answer_123",json.dumps(client.call_args.args[0]))

    def test_feedback_and_isolation(self):
        f = self.f
        mid = f.remember("昇腾部署")["id"]
        cid = f.recall("部署")["call_id"]
        for g in (self.open("x"),self.open(space="c")):
            self.assertEqual(g.recall("部署")["hits"],[])
            self.assertFalse(g.explain(cid))
            with self.assertRaises(ValueError):
                g.outcome(cid,mid,True)
            with self.assertRaises(ValueError):
                g.forget(mid)
        f.outcome(cid,mid,True)
        self.assertEqual(f.explain(cid)[0]["vote"],1)
        with self.assertRaises(ValueError):
            f.outcome(cid,mid,True)

    def test_delete(self):
        f = self.f
        mid = f.remember("old","name")["id"]
        cid = f.recall("old")["call_id"]
        f.remember("new","name",replace=True)
        self.assertEqual(f.forget(mid)["deleted"],2)
        self.assertFalse(f.explain(cid))
        self.assertFalse(f.timeline("name"))
        self.assertFalse(f.rows("SELECT * FROM idx"))
        self.assertFalse(f.rows("SELECT * FROM stems"))
        self.assertFalse(f.rows("SELECT * FROM links"))
        self.assertFalse(f.rows("SELECT * FROM events"))

    def test_two_hops(self):
        f = self.f
        a = f.remember("小明在华为工作",session="one")
        f.remember("华为总部位于深圳",session="two")
        f.remember("深圳位于广东",session="three")
        self.open(space="other").remember("华为位于机密地点")
        self.assertEqual(len(f.recall("小明",mode="hybrid")["hits"]),1)
        self.assertEqual(len(f.recall("小明",as_of=a["start"])["hits"]),1)
        result = f.recall("小明")
        hits = result["hits"]
        self.assertEqual(len(hits),3)
        self.assertEqual(hits[-1]["via"],["华为","深圳"])
        self.assertEqual(f.explain(result["call_id"])[-1]["via"],["华为","深圳"])
        f.forget(a["id"])
        self.assertFalse(any(h["via"] for h in f.explain(result["call_id"])))

    def test_key_inference(self):
        a = self.f.remember("Alice works at Acme.",infer_key=True)
        b = self.f.remember("Alice works for Acme",infer_key=True)
        self.assertEqual(a["id"],b["id"])
        self.assertEqual(self.f.remember("Alice works for Beta",infer_key=True)["status"],"pending")
        self.assertEqual(self.f.recall("Acme")["hits"][0]["name"],"fact/alice/employer")
        self.assertFalse(self.f.recall("Beta")["hits"])
        with self.assertRaises(ValueError):
            self.f.remember("Alice works for Beta?",infer_key=True)

    def test_calendar(self):
        self.assertEqual(event_day("昨天","2024-03-01"),"2024-02-29")
        self.assertEqual(event_day("on 8 May, 2023","2024-01-01"),"2023-05-08")
        f = self.f
        a = f.remember("昨天完成部署",reference_date="2024-03-01")
        hits = f.recall("2024年2月29日")["hits"]
        self.assertEqual(hits[0]["id"],a["id"])
        self.assertFalse(f.recall("2024年2月29日",as_of="2024-03-01T00:00:00Z")["hits"])
        self.assertEqual(token_f1(answer("When did it happen?",hits),"29 February 2024"),1)

    def test_importance(self):
        f = self.f
        f.remember("priority fast",importance=1)
        f.remember("priority slow",importance=0)
        self.assertEqual(f.recall("priority",half_life_days=30)["hits"][0]["body"],"priority fast")
        with self.assertRaises(ValueError):
            f.remember("test",importance=-1)

    def test_upgrade(self):
        path = self.path.with_name("legacy.sqlite")
        db = sqlite3.connect(path)
        db.executescript(SCHEMA)
        db.execute("INSERT INTO memories(owner,space,body,status,start) VALUES('a','b','running','active','2020')")
        db.execute("INSERT INTO idx(rowid,scope,keywords) VALUES(1,?,'running')",(self.f.token,))
        db.commit()
        db.close()
        for _ in range(2):
            migrated = Field(path,"a","b")
            self.addCleanup(migrated.db.close)
            self.assertEqual(len(migrated.recall("run")["hits"]),1)
            self.assertEqual(migrated.recall("run",mode="classic")["hits"],[])

    def test_context_boundaries(self):
        f = self.f
        first = f.remember("Ann: Where is the manual?", session="s")
        f.remember("Secret",session="other")
        self.open(space="private").remember("Private",session="s")
        reply = f.remember("Bo: Upstairs",session="s")
        f.remember("Wrong kind",kind="dynamic",session="s")
        self.assertEqual([r["id"] for r in f.recall("manual",as_of=first["start"])["hits"]],[first["id"]])
        hits = f.recall("manual",kind="fact")["hits"]
        self.assertEqual({r["id"] for r in hits},{first["id"],reply["id"]})
        self.assertEqual(len(f.recall("manual",limit=1)["hits"]),1)
        self.assertEqual(len(f.recall("manual",mode="classic")["hits"]),1)

    def test_rewrite(self):
        f = self.f
        f.remember("HBM 64GB")
        self.assertEqual(f.recall("请问显存是多少？")["hits"][0]["body"],"HBM 64GB")
        self.assertFalse(f.recall("显存",mode="classic")["hits"])
        f.remember("Rae bought apples")
        self.assertEqual(f.recall("What did she buy?")["hits"][0]["body"],"Rae bought apples")
        self.assertFalse(f.recall("unknown")["hits"])
        with self.assertRaises(ValueError):
            f.recall("HBM",mode="invalid")

    def test_persistence(self):
        a = self.f.remember("HCCL 超时","", "gotcha")
        self.assertEqual(a,self.open().remember("HCCL 超时",kind="gotcha"))
        self.assertFalse(self.f.recall("hccl",kind="procedure")["hits"])
        self.assertEqual(self.open().recall("超时")["hits"][0]["id"],a["id"])

    def test_validation(self):
        with self.assertRaises(ValueError):
            invoke(self.f,"remember",dict(text="test",replace="false"))
        with self.assertRaises(ValueError):
            self.f.recall("test",as_of="2025-01-01")

    def test_stdio(self):
        requests = [("initialize",{}),("tools/list",{}),
                    ("tools/call",dict(name="remember",arguments={"text":"昇腾"})),
                    ("tools/call",dict(name="recall",arguments={"query":"昇腾"}))]
        payload = "".join(json.dumps(dict(jsonrpc="2.0",id=i,method=m,params=p))+"\n"
                          for i,(m,p) in enumerate(requests))
        out = subprocess.check_output([sys.executable,str(Path(__file__).with_name("memo_field.py")),
                                      "--db",":memory:","mcp"],input=payload,encoding="utf8")
        rows = [json.loads(x)["result"] for x in out.splitlines()]
        self.assertEqual(len(rows[1]["tools"]),10)
        self.assertEqual(json.loads(rows[-1]["content"][0]["text"])["hits"][0]["body"],"昇腾")
