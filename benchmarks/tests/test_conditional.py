import unittest
from unittest.mock import patch
from conditional_v08 import process

class ConditionalTests(unittest.TestCase):
    ev={"a":{"text":"A"},"b":{"text":"B"}}
    @patch("conditional_v08.filter_refs")
    @patch("conditional_v08.chat",return_value=("N",[]))
    def test_no_competition(self,c,f):
        r=process("q",self.ev,"ok")
        self.assertEqual(r["prediction"],"ok")
        f.assert_not_called()

    @patch("conditional_v08.chat",side_effect=[("C",[]),("YES",[])])
    @patch("conditional_v08.filter_refs",return_value=({"a":{"text":"A"}},"1"))
    @patch("conditional_v08.answer",return_value="insufficient information")
    @patch("conditional_v08.retry",return_value="restored")
    def test_fallback(self,retry,answer,f,c):
        r=process("q",self.ev,"insufficient information")
        self.assertTrue(r["fallback"])
        self.assertEqual(r["prediction"],"restored")
        retry.assert_called_once_with("q",self.ev,"insufficient information")

    @patch("conditional_v08.chat",side_effect=[("X",[]),("MISMATCH",[])])
    @patch("conditional_v08.retry",return_value="wrong")
    def test_unsupported(self,retry,c):
        r=process("q",self.ev,"insufficient information")
        self.assertEqual(r["prediction"],"insufficient information")

