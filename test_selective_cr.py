import unittest
from unittest.mock import patch
from selective_cr import date_proof,decide,NO

class SelectiveTests(unittest.TestCase):
    def test_calendar(self):
        ev={"D1:1":dict(date="2023-02-09",text="Ann: I played tennis last Wednesday.")}
        q="When did Ann play tennis?"
        ok=dict(check="OK")
        self.assertEqual(date_proof(q,ev,"2023-02-08",ok)["phrase"],"last wednesday")
        for question,p,state in [(q,"2023-02-01",ok),(q,"2023-02",ok),(q,"2023-02-08",dict(check="MISMATCH\nreason")),(q.replace("Ann","Bob"),"2023-02-08",ok)]:
            self.assertIsNone(date_proof(question,ev,p,state))
    @patch("selective_cr.check")
    def test_skip(self,check):
        for flag in "NC":
            self.assertEqual(decide("Where?",{},[],dict(flag=flag),dict(candidate="Rome"),"Rome")["answer"],"Rome")
        check.assert_not_called()
    @patch("selective_cr.chat")
    @patch("selective_cr.check")
    def test_conflict(self,check,chat):
        for p,v,status in [("No","1","ANSWER"),("Not Tom","0","ANSWER"),("Bob, not Tom","1","PREMISE_CONFLICT")]:
            chat.return_value=(v,[])
            check.return_value=(p,None)
            x=decide("Who?",{},[],dict(flag="X"),dict(candidate=p),p)
            self.assertEqual(x["status"],status)
            if status=="PREMISE_CONFLICT":
                self.assertEqual((x["answer"],x["correction"]),(NO,p))
        self.assertEqual(chat.call_count,2)
