import unittest
from ablate_v013 import *

class V013Test(unittest.TestCase):
    def test_advice(self):
        self.assertTrue(advice("Can you suggest a good dinner?"))
        self.assertTrue(advice("Any tips on baking?"))
        self.assertFalse(advice("Remind me which dish you recommended?"))
        self.assertFalse(advice("What did I buy?"))
    def test_no_label_route(self):
        self.assertFalse(route("Where did I live?","Boston",{}))
        self.assertIn("refusal",route("Where did I live?","insufficient information",{}))
        self.assertIn("aggregation",route("How many cars did I have?","3",{}))
    def test_days(self):
        self.assertEqual(target_dates("ten days ago","2024/03/10"),["2024-02-29"])
        self.assertEqual(target_dates("four weeks ago","2024/03/10"),["2024-02-11"])
        self.assertEqual(target_dates("last Friday","2024/03/08"),["2024-03-01"])
    def test_supplement(self):
        d={"D1:0":dict(date="2023-05-01",text="user: two dogs"),"D2:0":dict(date="2023-05-05",text="user: three cats"),"D3:0":dict(date="2023-05-02",text="assistant: two")}
        with patch.object(lm.api,"chat",return_value=("D1:0,D3:0,D9:0,D2:0,D2:0",[])):
            self.assertEqual(recall("how many?","2023/05/05",d,["D1:0"]),["D2:0"])
    def test_citations(self):
        ev={"D1:0":dict(text="assistant: hi"),"D1:1":dict(text="user: hello")}
        self.assertEqual(parse("D1:0 | answer",ev,True),([],""))
        self.assertEqual(parse("D1:0 | answer",ev,False),(["D1:0"],"answer"))
        self.assertEqual(parse("D9:0 | 12",ev,False),([],""))
    def test_stages(self):
        base=(list(range(50)),list(range(10)),"3",{})
        context=dict(contexts(dict(advice=True,reasons=["advice"],extra=[20,40]),base))
        self.assertEqual(context["FTP"],(tuple(range(30))+(40,),True))
        self.assertEqual(context["P"],(tuple(range(10)),True))
        self.assertEqual(context["T"],(tuple(range(30)),False))
        self.assertEqual(context["F"],(tuple(range(10))+(20,40),False))
    def test_fallback(self):
        d={"D1:0":dict(date="2023-01-01",text="user: I recall three bikes")}
        with patch.object(lm.api,"chat",side_effect=[("D1:0 | 0",[]),("UNKNOWN",[])]):
            self.assertEqual(review("How many?","2023/05/05",d,list(d),"3",False)[0],"3")
        with patch.object(lm.api,"chat",side_effect=[("D1:0 | 5",[]),("KEEP",[])]):
            self.assertEqual(review("How many?","2023/05/05",d,list(d),"3",False)[0],"3")
    def test_no_trigger(self):
        self.assertEqual(set(dict(contexts(dict(advice=False,reasons=[],extra=[]),([],[],"Boston",{}))).values()),{None})
