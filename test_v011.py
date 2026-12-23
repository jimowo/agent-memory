import unittest
from unittest.mock import patch
from lme_v011 import diverse, events, competition, filtering, cv
from hybrid_v011 import fuse
from report_v011 import metrics, pair

class SelectionTests(unittest.TestCase):
    def test_diversity(self):
        pool=["D1:0","D1:1","D2:0","D2:1"]
        self.assertEqual(diverse(pool,2),["D1:0","D2:0"])
        self.assertEqual(diverse(pool[:1]),pool[:1])
        self.assertEqual(diverse([]),[])

    def test_events(self):
        d={"D1:1":dict(date="2023-05-01",text="user: I bought 2 cats"),
           "D1:2":dict(date="2023-05-01",text="user: I bought 2 cats"),
           "D0:2":dict(date="2023-04-01",text="user: I had 3 dogs")}
        self.assertEqual(events("How many cats and dogs?",d,list(d),2),["D0:2","D1:1"])

    def test_adapt_numbers(self):
        ev={f"D0:{i}":i for i in range(10)}
        with patch.object(cv,"chat",return_value=("6, 10",None)):
            self.assertEqual(competition("?",ev),("6","10"))
            self.assertEqual(list(filtering("?",ev)[0].values()),[5,9])
        for invalid in ["0,1","1,11","NONE","1 and 2",""]:
            with patch.object(cv,"chat",return_value=(invalid,None)):
                self.assertIsNone(competition("?",ev))
                self.assertEqual(filtering("?",ev)[0],ev)

    def test_fusion(self):
        self.assertEqual(fuse(["a","b"],["c","b"]),["b","a","c"])
        self.assertEqual(len(fuse(list(range(50)),list(range(50,100)))),30)

    def test_distinguish_session_and_turn(self):
        x=dict(haystack_sessions=[[dict(role="user",content="foo",has_answer=True),
                                    dict(role="assistant",content="bar")]],
               haystack_session_ids=["id"],answer_session_ids=["id"])
        m=metrics(x,["D0:1"])
        self.assertEqual((m["session_full"],m["full"]),(1,0))
        self.assertEqual(metrics(x,["D0:0"])["full"],1)

    def test_pair(self):
        self.assertEqual(pair([{"a":{"correct":a},"b":{"correct":b}}
                               for a,b in [(0,1),(1,1),(1,0),(1,0)]],"a","b"),(2,1))
