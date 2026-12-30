import unittest
from importlib.util import find_spec

from benchmarks.route101 import MODES, best, features, kernel, load, metric, train_only


class TestRoute101(unittest.TestCase):
    def test_ties_and_baselines(self):
        data = load()
        for name, baseline in (("beam", "graph"), ("locomo", "default")):
            rows = [r for r in data if r["name"] == name]
            self.assertEqual(best(rows), baseline)
            choices = [best([r]) for r in rows]
            s = metric(rows, choices, baseline)
            self.assertEqual(s["losses"], 0)
            for r, m in zip(rows, choices, strict=True):
                tied = [r["cost"][k] for k in MODES if r["scores"][k] == r["scores"][m]]
                self.assertEqual(r["cost"][m], min(tied))

    def test_normalization(self):
        self.assertEqual(features("Year 2024?"), features("year 2025?"))

    @unittest.skipUnless(find_spec("numpy"), "requires numpy for fitting")
    def test_held_out_labels_ignored(self):
        import numpy as np

        k = kernel(["a cat", "a dog", "a mouse"])
        y = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
        before = train_only(k, [0, 1], [2], y)
        y[2] = [0.0, 0.0]
        np.testing.assert_array_equal(before, train_only(k, [0, 1], [2], y))
