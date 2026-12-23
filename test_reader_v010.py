import unittest
from unittest.mock import patch
from reader_v010 import group,check,arms

class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.docs={"D1:1":{"text":"Ada: Who won?"},"D1:2":{"text":"Li: I won."},"D2:1":{"text":"Ada: Hi"}}
        self.t={"candidate":"Li","support":"D1:2"}
    def test_group(self):
        g=group(self.docs)
        self.assertEqual(list(g["Ada"]),["D1:1","D2:1"])
        self.assertEqual({k:v for d in g.values() for k,v in d.items()},self.docs)
    @patch("reader_v010.chat")
    def test_refusal(self,chat):
        for arm in arms:
            check("Who?",self.docs,[],dict(candidate="insufficient information"),arm)
        chat.assert_not_called()
    @patch("reader_v010.chat")
    def test_factorial(self,chat):
        for a in arms:
            chat.reset_mock()
            chat.side_effect=([("note",[])] if "B" in a else [])+[("1",[])]
            p,_=check("Who?",self.docs,["D1:2"],self.t,a)
            self.assertEqual(p,"Li")
            stage,data,prompt=chat.call_args.args
            self.assertEqual(stage,1)
            self.assertEqual("Ada" in data["conversation"],"A" in a)
            self.assertEqual("notes" in data,"B" in a)
            self.assertEqual("SAME episode" in prompt,"C" in a)
            if "B" in a:self.assertNotIn("answer",chat.call_args_list[0].args[1])
    @patch("reader_v010.chat",return_value=("0",[]))
    def test_block(self,chat):
        self.assertEqual(check("Who?",self.docs,["D1:2"],self.t,"C")[0],"insufficient information")
