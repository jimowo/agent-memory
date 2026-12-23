import unittest
from review_v015 import analyze, Counter, frozen, read, groups

class ReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=analyze()
        cls.order=[r for r in cls.rows if r['task']=='event_ordering']
    def test_sample(self):
        for variant in ['liteFTP','liteFP']:
            results=read(frozen/(variant+'.jsonl'))
            self.assertEqual(len(results),700)
            expected={r['id']:r for r in results if r['dataset']=='beam'}
            errors={i for i,r in expected.items() if ('-abstention-' in i or '-event_ordering-' in i) and not r['score']}
            actual={r['id'] for r in self.rows if variant=='liteFTP' or not r['fp_score']}
            self.assertEqual(actual,errors)
            for r in self.rows:self.assertEqual(r[variant],expected[r['id']]['answer'])
    def test_events(self):
        self.assertEqual(len(self.order),40)
        self.assertEqual(sum(len(r['events']) for r in self.order),213)
        self.assertEqual(len(groups),8)
        self.assertEqual(sum(all(e['hit']['final'] for e in r['events']) for r in self.order),7)
        for r in self.order:
            self.assertEqual(r['user_sessions'],r['session_total'])
            sets={k:set(v) for k,v in r['candidate_ids'].items()}
            self.assertTrue(sets['initial']<=sets['pre']<=sets['pool']<=sets['union'])
            self.assertTrue(sets['pre']<=sets['final'])
            self.assertTrue(sets['fp_final']<=sets['final'])
            for e in r['events']:
                self.assertEqual(bool(e['hit']['final']),e['status']=='已命中')
    def test_totals(self):
        self.assertEqual(Counter(r['kind'] for r in self.rows),{'检索':30,'事件':13,'误判':2,'不足':8,'冲突':5})
        self.assertEqual(Counter(e['status'] for r in self.order for e in r['events']),{'已命中':135,'两路均未召回':47,'融合未保留':24,'重排后截断':7})
