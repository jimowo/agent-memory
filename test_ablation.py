import unittest
from unittest.mock import patch
from ablate_v08 import filter_refs,retry

class GuardTests(unittest.TestCase):
    @patch("ablate_v08.chat")
    def test_keep_order(self,c):
        ev={"a":1,"b":2,"c":3}
        c.return_value=("3,1",[])
        self.assertEqual(list(filter_refs("q",ev)[0]),["a","c"])
        for value in ["NONE","6","1,9","1,4",""]:
            c.return_value=(value,[])
            self.assertEqual(filter_refs("q",ev)[0],ev)

    @patch("ablate_v08.chat")
    def test_retry(self,c):
        self.assertEqual(retry("q",{},"yes"),"yes")
        c.assert_not_called()
        c.return_value=("insufficient information",[])
        self.assertEqual(retry("q",{},"Insufficient information."),"insufficient information")
        c.assert_called_once()
