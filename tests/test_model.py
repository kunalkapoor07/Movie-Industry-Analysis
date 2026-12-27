import unittest

import findings
import movie_model


def film(title, year=2005, genres=("Drama",), budget=10e6, multiple=2.0, month=5):
    return {"title": title, "year": year, "month": month, "rating": "R", "genres": list(genres),
            "budget": budget, "gross": budget * multiple, "multiple": multiple}


class SimilarFilms(unittest.TestCase):
    def test_same_genre_and_closest_budget_by_ratio(self):
        films = [film("near", budget=12e6), film("half", budget=5e6), film("far", budget=100e6),
                 film("other genre", genres=("Horror",)), film("too old", year=1995)]
        names = [f["title"] for f in movie_model.similar_films(films, "Drama", 10e6, count=2)]
        self.assertEqual(names, ["near", "half"])

    def test_release_months(self):
        films = [film("june"), film("october", month=9)]
        self.assertEqual([f["title"] for f in movie_model.similar_films(films, "Drama", 10e6, (8, 9))], ["october"])


class SavedData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.films, cls.rejected = movie_model.load_films()

    def test_losing_films_are_kept(self):
        self.assertEqual((len(self.films), self.rejected), (3769, 59))
        self.assertGreater(sum(f["multiple"] < 1 for f in self.films), 900)

    def test_inflation_uses_each_year(self):
        avatar = next(f for f in self.films if f["title"] == "Avatar" and f["year"] == 2009)
        self.assertAlmostEqual(avatar["budget"] / 237e6, 258.811 / 214.537, places=2)

    def test_published_test_results(self):
        result = movie_model.train_and_test(self.films)
        self.assertEqual((result["train_films"], result["test_films"]), (2830, 928))
        misses = {name: round(row["typical_miss_factor"], 2) for name, row in result["results"].items()}
        self.assertEqual(misses, {"model": 2.04, "genre_multiple": 2.0, "similar_films": 2.07, "average_film": 3.04})

    def test_story_numbers(self):
        story = findings.build(self.films)
        self.assertEqual(story["overall"]["films"], 2745)
        self.assertEqual(story["genre"][0]["label"], "Animation")
        self.assertEqual(story["careers"]["rank_correlation"], 0.14)


if __name__ == "__main__":
    unittest.main()
