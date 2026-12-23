import unittest
from lme_graph import history,retrieve
from lme_coverage import coverage
class TestLME(unittest.TestCase):
    def test_no_labels_in_search(self):
        x=dict(question="When did I play tennis?",haystack_dates=["2023/05/20 (Sat) 02:21"],
               haystack_sessions=[[dict(role="user",content="I play tennis.",has_answer=True)]],
               question_id="123_abs",answer="ignore",haystack_session_ids=["answer_123"])
        d=history(x)
        r=retrieve(x)
        self.assertEqual(d,{"D0:0":{"date":"2023-05-20","text":"user: I play tennis."}})
        self.assertEqual(coverage(x,r["refs"]),(1,1))
        x["haystack_sessions"][0][0]["has_answer"]=False
        x["answer"]="something else"
        x["haystack_session_ids"]=["ordinary"]
        self.assertEqual(history(x),d)
        self.assertEqual(retrieve(x),r)
        self.assertEqual(coverage(x,r["refs"]),(0,0))
