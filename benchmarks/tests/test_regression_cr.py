import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from report_cr import finish

class RegressionTest(unittest.TestCase):
    def test_report_counts(self):
        arms=["v09","all","B","AB"]
        def row(i,s):
            return dict(id=i,scores=dict(zip(arms,s)))
        pos=[row(i,"CCRC") for i in range(1533)]
        neg=[row(i,"WRRR") for i in range(1533,1979)]
        with TemporaryDirectory() as d:
            finish(dict(positive=pos,negative=neg,time=pos[:320],other=pos[320:]),Path(d),arms)
            text=(Path(d)/"REPORT.md").read_text(encoding="utf8")
            self.assertIn("- B 相对 v09 答对数变化 -1533",text)
            self.assertIn("负样本误答数变化 -446",text)
    def test_verification_scope(self):
        import bench_qa10_v2 as api
        old=api.Chat
        try:
            import regression_cr as cr
            no="insufficient information"
            job=("P1","Where?",{"D1:1":{}},["D1:1"],"Rome",False)
            for initial,expected in [("Rome","C"),(no,"R")]:
                with patch.object(cr,"answer",return_value="Rome"),patch.object(cr,"process",return_value=dict(prediction=initial)),patch.object(cr,"resolve",return_value=("Rome",{"candidate":"Rome"})),patch.object(cr,"check",side_effect=[(no,None),("Rome","note"),(no,"note")]):
                    self.assertEqual(cr.evaluate(job)["scores"],dict(v09=expected,all="R",B="C",AB="R"))
        finally:api.Chat=old
