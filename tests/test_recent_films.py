import unittest
from collections import defaultdict

import fetch_recent_films as recent


def facts(**given):
    base = {"name": [{"v": "A Film"}], "genre": [{"v": "horror film"}, {"v": "comedy drama"}], "rating": [{"v": "PG-13"}],
            "day": [{"v": "2023-05-01T00:00:00Z", "q": "Q142"}, {"v": "2023-06-02T00:00:00Z", "q": "Q30"}],
            "budget": [{"v": "20000000"}], "gross": [{"v": "90", "q": "Q30"}, {"v": "150", "q": "Q13780930"}],
            "actor": [{"v": "Second", "q": "2"}, {"v": "Unlisted"}, {"v": "First", "q": "1"}],
            "director": [{"v": "Someone"}], "minutes": [{"v": "6000"}]}
    return defaultdict(list, {**base, **given})


class Tidy(unittest.TestCase):
    def test_worldwide_gross_american_release_and_billing_order(self):
        row = recent.tidy("Q1", facts())
        self.assertEqual((row["Worldwide Gross"], row["Release Date"], row["Runtime"]), (150, "Jun 02, 2023", 100))
        self.assertEqual(row["Actors"], "First|Second|Unlisted")
        self.assertEqual(row["Genre"], "Comedy, Drama, Horror")

    def test_a_gross_for_one_country_is_not_used_as_worldwide(self):
        self.assertIsNone(recent.tidy("Q1", facts(gross=[{"v": "90", "q": "Q30"}])))

    def test_older_films_and_missing_figures_are_left_out(self):
        self.assertIsNone(recent.tidy("Q1", facts(budget=[])))
        self.assertIsNone(recent.tidy("Q1", facts(day=[{"v": "2018-01-01T00:00:00Z"}])))


if __name__ == "__main__":
    unittest.main()
