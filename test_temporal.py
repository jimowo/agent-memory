import unittest
from temporal import candidates


class TemporalTests(unittest.TestCase):
    def test_units(self):
        options = candidates({"a":dict(date="2023-01-02",text="last week, last month, last year, last Saturday, yesterday")})
        self.assertEqual([v["value"] for v in options.values()],
                         ["the week before 2023-01-02","2022-12","2022","2022-12-31","2023-01-01"])
        self.assertEqual(options["T1"]["precision"],"week")

    def test_anchor(self):
        options = candidates({"a":dict(date="2024-02-28",text="tomorrow"),
                              "b":dict(date="2023-12-03",text="next month and last weekend")})
        self.assertEqual([v["value"] for v in options.values()],["2024-02-29","2024-01"])
