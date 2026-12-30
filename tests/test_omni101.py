import unittest

from benchmarks.omni101 import order, parse
from benchmarks.score_omni101 import points


class OmniScoring(unittest.TestCase):
    def test_ordering(self):
        self.assertEqual(order([1, 2, 3]), 1)
        self.assertEqual(order([3, 2, 1]), 0)
        self.assertEqual(order([1, 1, 1]), 0.5)
        self.assertEqual(order([-1, -1]), 0)
        self.assertEqual(order([1, -1]), 0.25)
        self.assertAlmostEqual(order([1, -1, 2]), 2 / 3)
        self.assertAlmostEqual(order([2, 1, 3]), 2 / 3)
        self.assertAlmostEqual(order([1, 1, 2]), (1 + 2 / (6**0.5)) / 2)

    def test_labels(self):
        self.assertEqual(parse("order", '{"positions":[{"position":1}]}', 2), [1, -1])
        for s, v in ((0.24, 0), (0.25, 0.5), (0.74, 0.5), (0.75, 1)):
            self.assertEqual(parse("item", '{"score":' + str(s) + "}", 0), v)
        self.assertEqual(parse("binary", '{"label":"CORRECT"}', 0), 1)
        self.assertEqual(parse("binary", '{"label":"wrong"}', 0), 0)
        with self.assertRaises(ValueError):
            parse("binary", "{}", 0)

    def test_question_average(self):
        self.assertEqual(
            points(
                {"name": "beam", "cat": "knowledge_update", "rc": [1, 0.5, 0]}, "rc"
            ),
            0.5,
        )
        self.assertEqual(
            points({"name": "beam", "cat": "event_ordering", "rc": [[1, 2]]}, "rc"), 1
        )
