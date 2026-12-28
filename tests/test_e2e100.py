import unittest

from benchmarks.score_e2e100 import MODES, SIZES, paired, score, token_f1


class PairedEvaluation(unittest.TestCase):
    def test_token_f1(self):
        self.assertAlmostEqual(token_f1("A, a B", "a b"), 4 / 5)
        self.assertEqual(token_f1("", "a"), 0)

    def test_both_directions(self):
        rows = [
            {"classic": {"score": c}, "graph": {"score": g}}
            for c, g in [(0, 1), (1, 0), (1, 1), (0, 1)]
        ]
        self.assertEqual(
            paired(rows), {"classic": 2, "graph": 3, "gain": 2, "loss": 1, "n": 4}
        )

    def test_coverage_partitions(self):
        for name, valid in (("beam", 355), ("locomo", 1533), ("zh", 40)):
            result = score(name)
            self.assertEqual(result["all"]["n"], SIZES[name])
            self.assertEqual(result["valid"]["n"], valid)
            for key in ("n", *MODES, "gain", "loss"):
                for groups, total in (("coverage", "valid"), ("category", "all")):
                    self.assertEqual(
                        sum(row[key] for row in result[groups].values()),
                        result[total][key],
                    )
