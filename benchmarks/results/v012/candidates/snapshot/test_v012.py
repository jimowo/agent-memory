import unittest
from unittest.mock import patch
from lme_v012 import depth,guard,risks,zero,lm
from rank_v012 import protected,h

class V012(unittest.TestCase):
    def test_depth(self):
        self.assertEqual(depth("How many distinct classes did I go to last week?"),20)
        self.assertEqual(depth("Which did I visit first?"),15)
        self.assertEqual(depth("Where do I live?"),10)
    def test_old_candidates(self):
        a=list(range(50))
        b=list(range(30,80))
        pool=protected(a,b)
        self.assertEqual(pool[:30],h.fuse(a,b))
        self.assertEqual(len(set(pool)),50)
        self.assertTrue(set(range(50,64))<=set(pool))
        self.assertTrue(set(range(6))<=set(pool))
    def test_identical_branches(self):
        a=list(range(50))
        self.assertEqual(protected(a,a),a)
    def test_protect_scarce(self):
        g=list(range(50))
        d=list(range(38))+list(range(60,72))
        pool=protected(g,d)
        self.assertTrue(set(range(60,72))<=set(pool))
        self.assertEqual(len(pool),50)
    def test_zero(self):
        for p in ("0","0.","Zero times","$0.00","Never","0 hours"):
            self.assertTrue(zero.search(p),p)
        for p in ("0.5 hours","01/02/2023","0:30","10","$0.75"):
            self.assertFalse(zero.search(p),p)
    def test_absence(self):
        with patch.object(lm.api,"chat",return_value=("1",[])) as judge:
            p,reasons=guard("How many times did I go?","0",dict(flag="N"),{},[])
            self.assertIn("zero",reasons)
            self.assertTrue(lm.refusal(p))
            self.assertNotIn("reference",judge.call_args.args[1])
    def test_supported_zero(self):
        with patch.object(lm.api,"chat",return_value=("0",[])):
            p,_=guard("How many times did I go?","0",dict(flag="N"),{},[])
            self.assertEqual(p,"0")
    def test_no_double_refusal(self):
        with patch.object(lm.api,"chat") as judge:
            self.assertFalse(risks("Why?","insufficient information",dict(flag="X"),{}))
            judge.assert_not_called()
    def test_missing(self):
        self.assertIn("missing",risks("Where did I see an owl?","park",dict(flag="N"),dict(a=dict(text="user: I saw an eagle in the park"))))

from selective_v012 import decide
class GateTests(unittest.TestCase):
    def test_conflict(self):
        self.assertTrue(decide("What did my sister buy?",["my brother bought a bike"],"SWAP|my sister|my brother",False))
    def test_no_invented_quote(self):
        self.assertFalse(decide("What did my sister buy?",["my friend bought a bike"],"SWAP|my sister|my brother",False))
    def test_same_object(self):
        self.assertFalse(decide("What did my sister buy?",["my sister bought a bike"],"SWAP|sister|my sister",False))
    def test_proof(self):
        self.assertFalse(decide("How many books?",["I bought no books."],"PROOF|I bought no books",True))
        self.assertTrue(decide("How many books?",["I bought cars."],"PROOF|I bought no books",True))
        self.assertTrue(decide("How many books?",["I bought cars."],"UNKNOWN",True))
