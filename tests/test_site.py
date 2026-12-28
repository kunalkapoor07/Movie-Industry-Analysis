"""Open the page in Chrome and compare the planner with the Python rules."""
import math
import unittest

import numpy as np
from playwright.sync_api import sync_playwright

import estimator
import movie_model

PAGE = (movie_model.BASE / "docs" / "index.html").as_uri()


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.films = movie_model.planner_films()
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(channel="chrome")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.errors = []
        self.page = self.browser.new_page(viewport={"width": 390, "height": 800})
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.goto(PAGE)

    def tearDown(self):
        overflow = self.page.evaluate("document.documentElement.scrollWidth - innerWidth")
        self.page.close()
        self.assertEqual(self.errors, [])
        self.assertLessEqual(overflow, 0, "the page scrolls sideways on a phone")

    def test_planner_picks_the_same_films_as_python(self):
        for genre, budget, months in (("Horror", 9.5, None), ("Animation", 100, None), ("Drama", 20, [8, 9])):
            with self.subTest(genre=genre):
                picked = self.page.evaluate("([g, b, m]) => similarFilms(g, b, m).map(f => [f.title, f.year])",
                                            [genre, budget, months])
                expected = movie_model.similar_films(self.films, genre, budget * 1e6, months)
                self.assertEqual(sorted(map(tuple, picked)), sorted((f["title"], f["year"]) for f in expected))
                lost = self.page.evaluate("([g, b, m]) => outlook(similarFilms(g, b, m), b).lost",
                                          [genre, budget, months])
                self.assertEqual(lost, sum(f["multiple"] < 1 for f in expected))

    def test_controls_change_the_answer(self):
        before = self.page.locator("#verdict").inner_text()
        self.page.select_option("#genre", "Drama")
        self.assertNotEqual(before, self.page.locator("#verdict").inner_text())
        self.assertEqual(self.page.locator("#dots circle").count(), movie_model.SIMILAR_FILMS)
        self.page.locator("#budget").press("End")
        self.assertEqual(self.page.locator("#budget-text").inner_text(), "$400M")
        self.assertTrue(math.isfinite(self.page.evaluate("outlook(shown, 400).typical")))

    def test_estimate_matches_python(self):
        films = estimator.load()
        chosen = estimator.test(films)["chosen"]
        genres, _, people, fitted = estimator.train(films, movie_model.RECENT_YEARS[1])
        wan = estimator.shrunk(people["directors", "James Wan"])
        idea = {"budget": 20e6, "genres": ["Horror", "Mystery"], "rating": "R", "month": 8,
                "record": {"director": wan, "cast": 0.0, "in_series": 0.0, "series": 0.0, "length": math.log10(100 / 110)}}
        expected = estimator.predict(fitted[chosen], [idea], genres, estimator.CHOICES[chosen])[0]
        plan = {"budget": 20, "genres": ["Horror", "Mystery"], "rating": "R", "months": [8], "minutes": 100,
                "director": ["James Wan"], "cast": [], "follows": ""}
        shown = self.page.evaluate("p => Object.values(effects(p)).reduce((a, b) => a + b, 0)", plan)
        self.assertAlmostEqual(shown, expected, places=2)
        misses = np.array(self.page.evaluate("MODEL.misses"))
        self.assertAlmostEqual(self.page.evaluate("p => estimate(p).chance", plan),
                               estimator.chance_below_cost(shown, 20e6, misses), places=6)

    def test_example_shows_what_each_detail_changes(self):
        self.page.locator("#example").click()
        self.assertEqual(self.page.locator("#effects tbody tr").count(), 4)
        self.assertEqual(self.page.locator("#unknown").inner_text(), "")

    def test_recent_people_and_films_can_be_picked(self):
        self.assertTrue(self.page.evaluate("Boolean(MODEL.earlier['Barbie (2023)'] && MODEL.directors['Greta Gerwig'])"))
        years = self.page.evaluate("[...new Set(FILMS.map(f => f.year))]")
        self.assertIn(2025, years)
        self.assertFalse(set(movie_model.CLOSED_YEARS) & set(years))

    def test_unknown_names_are_reported_and_ignored(self):
        before = self.page.locator("#verdict").inner_text()
        self.page.locator("#people summary").click()
        self.page.fill("#director", "Nobody At All")
        self.assertIn("Nobody At All", self.page.locator("#unknown").inner_text())
        self.assertEqual(before, self.page.locator("#verdict").inner_text())

    def test_dots_can_be_read_with_the_keyboard(self):
        self.page.locator("#dots svg").press("ArrowRight")
        self.assertIn("grossed", self.page.locator("#film-readout").inner_text())


if __name__ == "__main__":
    unittest.main()
