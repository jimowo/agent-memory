import unittest
from qa_dates import date_grade


class DateTests(unittest.TestCase):
    def test_weekday(self):
        ref = "The sunday before 25 May 2023"
        self.assertEqual(date_grade(ref,"2023-05-21"),1)
        self.assertEqual(date_grade(ref,"2023-05-20"),0)
        self.assertEqual(date_grade("Sunday before 2023-05-21","2023-05-14"),1)

    def test_precision(self):
        ref = "The week before 9 June 2023"
        self.assertEqual(date_grade(ref,"the week before 2023-06-09"),1)
        self.assertEqual(date_grade(ref,"2023-06-02"),0)
        self.assertEqual(date_grade("June 2023","2023-06"),1)
        self.assertEqual(date_grade("June 2023","2023-06-01"),0)

    def test_relative(self):
        self.assertEqual(date_grade(2022,"Last year (before 2023-05-08)."),1)
        self.assertEqual(date_grade("January 2024","Next month (relative to 2023-12-03)."),1)
        self.assertEqual(date_grade(2022,"Last year (relative to 2023-05-08, meaning 2021)."),0)

    def test_invalid(self):
        self.assertIsNone(date_grade("unknown","unknown"))
        self.assertEqual(date_grade("1 March 2023","2023-02-29"),0)
