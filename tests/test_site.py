"""Open the page in Chrome and compare the planner with the Python rules."""
import math
import unittest

from playwright.sync_api import sync_playwright

import movie_model

PAGE = (movie_model.BASE / "docs" / "index.html").as_uri()


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.films, _ = movie_model.load_films()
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
        self.page.select_option("#genre", "History")
        self.assertNotEqual(before, self.page.locator("#verdict").inner_text())
        self.assertEqual(self.page.locator("#dots circle").count(), movie_model.SIMILAR_FILMS)
        self.page.locator("#budget").press("End")
        self.assertEqual(self.page.locator("#budget-text").inner_text(), "$400M")
        self.assertTrue(math.isfinite(self.page.evaluate("outlook(shown, 400).typical")))

    def test_dots_can_be_read_with_the_keyboard(self):
        self.page.locator("#dots svg").press("ArrowRight")
        self.assertIn("grossed", self.page.locator("#film-readout").inner_text())


if __name__ == "__main__":
    unittest.main()
