import unittest
from unittest.mock import patch
from events_v015 import *
from proof_v015 import needs_proof,extract_fact

class EventsTest(unittest.TestCase):
    def setUp(self):
        self.d={k:dict(text='user: something',date='2024-01-01') for k in ['D0:0','D0:2','D1:0','D1:2','D2:0']}
        self.d['D0:1']=dict(text='assistant: try this',date='2024-01-01')
    def test_routing(self):
        self.assertTrue(sequence('What is the order of the trips I took?'))
        self.assertFalse(sequence('What did I order from the shop?'))
        self.assertFalse(risky('Why was it that way?',REFUSE))
        self.assertTrue(risky('What specific advice did she give?', 'A'))
        self.assertFalse(needs_proof('What are some ways I can structure my workday?', 'A'))
        self.assertFalse(needs_proof('What was the first topic in our previous chat?', 'A'))
    def test_protect(self):
        self.assertEqual(protect(self.d,['D0:0','D0:2','D0:1'],['D1:0','D0:0','D2:0'],['D2:0']),['D1:0','D0:2'])
    def test_scan(self):
        with patch.object(lm.api,'chat',return_value=('D0:0,D0:1,D1:2,D3:0,D1:2',[])):
            self.assertEqual(active('events?',self.d,['D0:0']),['D1:2'])
    def test_ledger(self):
        with patch.object(lm.api,'chat',return_value=('D1:0 | A\nD0:2 | B',[])):
            self.assertEqual(ledger('List two items I brought up','',self.d,self.d)[0],'1. B\n2. A')
            self.assertEqual(ledger('List two events earliest to latest','',self.d,self.d)[0],'1. A\n2. B')
            self.assertIsNone(ledger('List three items','',self.d,self.d)[0])
            self.assertIsNone(ledger('List two items','',self.d,['D0:2'])[0])
    def test_proof(self):
        for raw,status in [('MISSING','missing'),('D0:0 | hello','found'),('D0:1 | no','invalid')]:
            with patch.object(lm.api,'chat',return_value=(raw,[])):
                self.assertEqual(extract_fact('What?', '',self.d,self.d)[0],status)
    def test_no_calls(self):
        old=dict(answers={'liteFTP':'v','liteFP':'p','B':'b'},full_scan=False,lite_scan=False)
        with patch.object(lm.api,'chat') as chat:
            r=infer('When?', '',self.d,[],[],[],[],old)
            self.assertEqual(r['answers']['ABCD'],'v')
            chat.assert_not_called()
