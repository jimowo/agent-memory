import unittest
from temporal_v09 import parse,apply,search

class TestP0(unittest.TestCase):
    def test_spans(self):
        ev={"D1:1":dict(date="2024-01-01",text="Day before yesterday and day after tomorrow, August last year. Last night, two months ago, one year ago.")}
        self.assertEqual([x["value"] for x in parse(ev).values()],
                         ["2023-12-30","2024-01-03","August 2023","2023-12-31","2023-11","2023"])
    def test_precision(self):
        ev={"D2:1":dict(date="2024-03-01",text="yesterday last weekend last summer a few years ago")}
        opts=parse(ev)
        self.assertEqual(opts["T1"]["value"],"2024-02-29")
        self.assertEqual([x["precision"] for x in opts.values()],["day","weekend","season","year"])
    def test_block(self):
        p="insufficient information"
        t=dict(pre="one",support="NONE",parsed=dict(value="two"))
        self.assertEqual(apply(p,["D1:1"],t,"AC"),p)
        t["support"]="D1:1"
        self.assertEqual(apply(p,["D1:1"],t,"C"),"one")
        self.assertEqual(apply(p,["D1:1"],t,"AC"),"two")
        self.assertEqual(apply(p,["D1:1"],t,""),p)
    def test_search(self):
        docs={k:dict(text=v) for k,v in zip(["D1:1","D1:2","D2:2"],["Joe started painting","Yesterday","hello"])}
        self.assertEqual(search("When did Joe start painting?",docs,["D1:1"]),["D1:2","D2:2"])

class TestGated(unittest.TestCase):
    def test_lazy(self):
        from unittest.mock import patch
        from temporal_v09 import resolve
        docs={"D1:1":dict(date="2024-01-01",text="A: I arrived yesterday.")}
        state=dict(kept=list(docs),baseline="2023-12-31",prediction="2023-12-31",
                   filtered=False,fallback=False,retried=False,check=None,flag="N")
        with patch("temporal_v09.search") as search:
            p,t=resolve("When did A arrive?",docs,list(docs),state)
            search.assert_not_called()
            self.assertEqual(p,state["prediction"])

    def test_new_answer(self):
        from unittest.mock import patch
        from temporal_v09 import resolve
        docs={"D1:1":dict(date="2024-01-01",text="A: Hey!"),
              "D1:2":dict(date="2024-01-01",text="A: I arrived yesterday.")}
        no="insufficient information"
        state=dict(kept=["D1:1"],baseline=no,prediction=no,filtered=False,
                   fallback=False,retried=False,check=None,flag="N")
        for verdict in ("0","1"):
            with patch("temporal_v09.chat",side_effect=[("D1:2|2023-12-31",[]),(verdict,[])]) as chat:
                p,t=resolve("When did A arrive?",docs,["D1:1"],state,"independent")
                self.assertEqual(chat.call_count,2)
                self.assertEqual(p,no if verdict=="0" else "2023-12-31")
