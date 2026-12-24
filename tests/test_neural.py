import unittest
from importlib.util import find_spec

from benchmarks.engineering import corpus


class FixtureTest(unittest.TestCase):
    def test_fixed_denominators(self):
        docs, questions, gold = corpus()
        self.assertEqual(len(docs), 120)
        self.assertEqual(len(set(questions)), 40)
        self.assertEqual([len(g) for g in gold], [1] * 30 + [2] * 10)
        self.assertEqual(corpus(), (docs, questions, gold))


@unittest.skipUnless(find_spec("numpy"), "requires numpy")
class NeuralTest(unittest.TestCase):
    def test_sparse_empty_and_ties(self):
        from memo_field.neural import SparseIndex

        index = SparseIndex([{2: 1}, {3: 4}, {2: 1, 3: 2}])
        self.assertEqual(index.search({2: 1}), [0, 2])
        self.assertEqual(index.search({2: 1, 3: 1}), [1, 2, 0])
        self.assertEqual(index.search({4: 8}), [])
        self.assertEqual(index.search({}), [])
        self.assertEqual(sum(a.nbytes for a in index.arrays()), 52)

    def test_maxsim_only_reranks_candidates(self):
        import numpy as np

        from memo_field.neural import maxsim

        docs = [np.eye(2), np.array([[1.0, 0.0]]), np.eye(2)]
        self.assertEqual(maxsim(np.eye(2), docs, [1, 0]), [0, 1])
        self.assertEqual(maxsim(np.eye(2), docs, []), [])

    def test_budget_and_normalization(self):
        import numpy as np

        from memo_field.neural import normalize, rrf

        self.assertEqual(len(rrf(list(range(80)), list(range(40, 100)))), 50)
        self.assertEqual(rrf([0, 1], [2, 1], [3, 1])[0], 1)
        np.testing.assert_allclose(
            normalize(np.array([[3.0, 4.0], [0.0, 0.0]])), [[0.6, 0.8], [0.0, 0.0]]
        )

    def test_snapshot_search(self):
        from memo_field.neural import NeuralIndex

        class Local:
            model = "splade"

            def encode(self, s):
                return {"sparse": {ord(c): 1 for c in s}}

        index = NeuralIndex(Local(), ["缓存", "数据库", "数据库回滚"])
        self.assertEqual(index.search("库回滚"), [2, 1])
        with self.assertRaises(ValueError):
            index.search("库", "multi")
        with self.assertRaises(ValueError):
            NeuralIndex(Local(), [])

    def test_complete_pair(self):
        from benchmarks.representations import metrics

        report = metrics([[3, 1], [2, 3, 1, 4, 6, 7]], [{3}, {2, 7}])
        self.assertEqual(
            report, {"single_at_5": 1, "pair_complete_at_5": 0, "recalled_at_50": 3}
        )

    def test_field_visibility_and_stale_index(self):
        from memo_field import Field
        from memo_field.neural import FieldIndex

        class Local:
            model = "splade"

            def encode(self, s):
                return {"sparse": {ord(c): 1 for c in s}}

        f = Field(":memory:", "dev", "project")
        self.addCleanup(f.db.close)
        self.assertEqual(FieldIndex(f, Local()).search("cache"), [])
        r = f.remember("cache v1", key="cache")
        snapshot = FieldIndex(f, Local())
        self.assertEqual(snapshot.search("cache")[0]["id"], r["id"])
        f.remember("cache v2", key="cache", replace=True)
        with self.assertRaisesRegex(ValueError, "rebuild"):
            snapshot.search("cache")
        previous = FieldIndex(f, Local(), as_of=r["start"])
        self.assertEqual(previous.search("cache")[0]["body"], "cache v1")
        f.forget(r["id"])
        with self.assertRaisesRegex(ValueError, "rebuild"):
            previous.search("cache")
