import unittest
from blind_v08 import rule

class Normalization(unittest.TestCase):
    def test_cases(self):
        for ref,answer,v in [("September, 2023","2023-09",1),("17 August, 2023","2023-08-17",1),
            ("August 17, 2023","2023-08-17",1),("July, 2023","2023-07-09",0),
            ("in 2022","2022",1),(" two ","2",1),("book","Insufficient information.",0),
            ("single","single parent",None),("The week before 9 June 2023","2023-06-02",0)]:
            with self.subTest(ref=ref):
                self.assertEqual(rule(dict(reference=ref,prediction=answer,question="What?")),v)
