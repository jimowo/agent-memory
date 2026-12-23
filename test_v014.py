import unittest
from unittest.mock import patch
import optimize_v014 as m

class TestV014(unittest.TestCase):
    def test_failed_review(self):
        x=dict(question="How many books?",question_date="today")
        base=(["a","b"],["a"],"3",{})
        with patch.object(m,"review",side_effect=ValueError("invalid output")):
            result=m.evaluate(x,{},base,None,only="liteFTP")
            self.assertEqual(result["answers"]["liteFTP"],"3")
            self.assertTrue(result["traces"]["read-a,b"]["invalid_review_fallback"])
        with patch.object(m,"review",side_effect=ValueError("offline cache miss")):
            with self.assertRaises(ValueError):m.evaluate(x,{},base,None,only="liteFTP")
    def test_routing(self):
        self.assertTrue(m.economical("Where?", "insufficient information"))
        self.assertTrue(m.economical("Which came first?", "A"))
        self.assertTrue(m.economical("Can you recommend music?", "B"))
        self.assertFalse(m.economical("How many books?", "3"))

    def test_audit(self):
        self.assertTrue(m.requires_audit("How much total?", "$2,300", "$2,310.50"))
        self.assertFalse(m.requires_audit("How many?", "3", "3 items"))
        self.assertFalse(m.requires_audit("What year?", "2015", "2016"))
        self.assertFalse(m.requires_audit("How many?", "insufficient information", "3"))

    def test_citations(self):
        d={"u":dict(text="user: fact",date="today"),"a":dict(text="assistant: answer",date="today")}
        for raw,block in [("CHANGE|u",False),("CHANGE|a",True),("CHANGE|u,x",True),("KEEP",True)]:
            with patch.object(m.lm.api,"chat",return_value=(raw,[])):
                self.assertEqual(m.check_change("How many?","today",d,"1","2",dict(refs=list(d),citations=["u"]))["block"],block)

    def test_lite_isolation(self):
        x=dict(question="How many books?",question_date="today")
        base=(["a","b"],["a"],"3",{})
        with patch.object(m,"recall") as scan, patch.object(m,"review",return_value=("4",{})), patch.object(m,"check_change",return_value={"block":True}) as check:
            result=m.evaluate(x,{},base,None,only="liteFTP")
            self.assertEqual(result["answers"],{"B":"3","liteFTP":"4"})
            check.assert_not_called()
            guarded=m.evaluate(x,{},base,None,only="liteFTPG")
            self.assertEqual(guarded["answers"]["liteFTPG"],"3")
            scan.assert_not_called()
