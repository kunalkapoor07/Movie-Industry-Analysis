"""Print how well each method predicted films released after its training data."""
import movie_model

NAMES = {"model": "Ridge regression", "genre_multiple": "Budget x usual genre multiple",
         "similar_films": "40 most similar films", "average_film": "Same guess for every film"}

if __name__ == "__main__":
    films, rejected = movie_model.load_films()
    result = movie_model.train_and_test(films)
    print(f"{len(films):,} films used, {rejected} rejected")
    print(f"Trained on {result['train_films']:,} films to {movie_model.LAST_TRAIN_YEAR}, "
          f"tested on {result['test_films']:,} from {result['test_years'][0]} to {result['test_years'][1]}\n")
    print(f"{'Method':32}{'Typical miss':>14}{'Within double':>15}{'R squared':>11}")
    for key, scores in result["results"].items():
        print(f"{NAMES[key]:32}{'x' + format(scores['typical_miss_factor'], '.2f'):>14}"
              f"{scores['within_double']:>15.1%}{scores['r_squared']:>11.2f}")
    print(f"\nSimilar films expected {result['similar_expected_loss']:.1%} to gross less than their budget. "
          f"{result['similar_actual_loss']:.1%} did.")
