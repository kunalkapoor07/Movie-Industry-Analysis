/* Same rules as similar_films() in movie_model.py. tests/test_site.py compares the two. */
"use strict";

const FILMS = DATA.films.map(([title, year, month, genres, budget, gross]) =>
  ({ title, year, month, genres, budget: budget / 1000, gross: gross / 1000, multiple: gross / budget }));

function similarFilms(genre, budget, months) {
  const number = DATA.genres.indexOf(genre);
  return FILMS.filter((f) => f.genres.includes(number) && (!months || months.includes(f.month)))
    .map((film) => ({ film, distance: Math.abs(Math.log(film.budget / budget)) }))
    .sort((a, b) => a.distance - b.distance)
    .slice(0, DATA.similar)
    .map((entry) => entry.film);
}

function quantile(sorted, share) {
  const at = (sorted.length - 1) * share;
  const low = Math.floor(at);
  return sorted[low] + (sorted[Math.min(low + 1, sorted.length - 1)] - sorted[low]) * (at - low);
}

function outlook(films, budget) {
  const multiples = films.map((f) => f.multiple).sort((a, b) => a - b);
  return {
    lost: films.filter((f) => f.multiple < 1).length,
    typical: quantile(multiples, 0.5) * budget,
    low: quantile(multiples, 0.1) * budget,
    high: quantile(multiples, 0.9) * budget,
  };
}
