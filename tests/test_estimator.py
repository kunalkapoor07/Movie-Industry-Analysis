import json
import unittest

import estimator
import movie_model


class Titles(unittest.TestCase):
    def test_series_name(self):
        for title in ("Toy Story", "Toy Story 3"):
            self.assertEqual(estimator.series_name(title), "toy story")
        self.assertEqual(estimator.series_name("Captain America: Civil War"), "captain america")
        self.assertIsNone(estimator.series_name("Up"))


class Records(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.films = estimator.load()
        cls.result = estimator.test(cls.films)

    def test_records_never_use_the_film_itself_or_later_ones(self):
        genres = movie_model.common_genres(self.films)
        base = movie_model.fit_ridge(self.films, genres, estimator.BASE_ALPHA)
        estimator.add_records(self.films, base)
        early = [dict(f["record"]) for f in self.films if f["year"] <= 2010]
        changed = [{**f, "gross": f["gross"] * 50} if f["year"] > 2010 else dict(f) for f in self.films]
        estimator.add_records(changed, base)
        self.assertEqual(early, [f["record"] for f in changed if f["year"] <= 2010])

    def test_a_first_film_has_no_record(self):
        genres = movie_model.common_genres(self.films)
        estimator.add_records(self.films, movie_model.fit_ridge(self.films, genres, estimator.BASE_ALPHA))
        first = self.films[0]["record"]
        self.assertEqual((first["director"], first["cast"], first["in_series"]), (0, 0, 0))

    def test_published_results(self):
        best = self.result["results"][self.result["chosen"]]
        self.assertEqual(self.result["chosen"], "everything")
        self.assertAlmostEqual(best["typical_miss_factor"], 1.90, places=2)
        self.assertAlmostEqual(best["within_double"], 0.536, places=2)
        self.assertGreater(self.result["gain_within_double"][0], 0)
        self.assertAlmostEqual(self.result["range_held"], 0.76, places=2)
        self.assertLess(self.result["brier"], self.result["brier_usual_rate"])

    def test_films_from_2020_never_reach_the_first_test(self):
        older = [f for f in self.films if f["year"] < 2020]
        self.assertEqual(estimator.test(older)["results"], self.result["results"])

    def test_published_results_on_later_films(self):
        recent, _ = estimator.test_recent(self.films, "everything")
        self.assertEqual((recent["open"]["films"], recent["closed"]["films"]), (130, 73))
        self.assertAlmostEqual(recent["open"]["planner"]["typical_miss_factor"], 1.83, places=2)
        self.assertAlmostEqual(recent["open"]["baseline"]["typical_miss_factor"], 2.08, places=2)
        self.assertAlmostEqual(recent["closed"]["lost"], 0.44, places=2)

    def test_saved_page_data_matches_a_fresh_fit(self):
        saved = json.loads(estimator.OUTPUT.read_text(encoding="utf-8").removeprefix("const MODEL = ").rstrip(";\n"))
        fresh = estimator.for_browser(self.films)
        for name, weight in fresh["weights"].items():
            self.assertAlmostEqual(saved["weights"][name], weight, places=3)
        self.assertEqual(saved["test"], fresh["test"])


if __name__ == "__main__":
    unittest.main()
