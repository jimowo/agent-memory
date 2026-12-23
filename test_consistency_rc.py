import unittest
from consistency_rc import signals,apply

class ConsistencyTests(unittest.TestCase):
    def check_turns(self,q,p,*turns):
        d={f'D1:{j}':dict(text=t) for j,t in enumerate(turns,1)}
        return signals(q,d,list(d),{},dict(answer=p,status="ANSWER"))
    def test_object(self):
        h=self.check_turns("Where did Ada take her kitten?","Boston","Ada: I took my puppy to Boston.")
        self.assertIn("O",h)
        self.assertEqual(apply({},h,"S"),{})
        self.assertEqual(apply({},h,"OS")["status"],"INSUFFICIENT")
    def test_alias(self):
        self.assertFalse(self.check_turns("Where did Ada take her dog?","Boston","Ada: I took my puppy and cat to Boston."))
    def test_actor(self):
        self.assertIn("S",self.check_turns("What did Ada enjoy cooking?","soup","Ada: What did you enjoy cooking?","Bob: I enjoy cooking soup."))
    def test_own_statement(self):
        self.assertFalse(self.check_turns("Where is Ada travelling?","Paris","Ada: Are you travelling? Planning a trip to Paris.","Bob: I am travelling."))
    def test_ignore_conflict(self):
        self.assertFalse(signals("Where?",{},[],{},dict(status="PREMISE_CONFLICT")))
