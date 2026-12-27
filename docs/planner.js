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

/* Same steps as predict() and chance_below_cost() in estimator.py. */
const RECORDS = { director: MODEL.directors, cast: MODEL.actors };
const effects = (plan) => {
  const w = MODEL.weights;
  const mean = (values) => (values.length ? values.reduce((a, b) => a + b, 0) / values.length : 0);
  const size = Math.log10(plan.budget * 1e6) - 7.5;
  const months = plan.months || DATA.months.map((_, i) => i);
  const record = (role) => mean(plan[role].map((name) => (RECORDS[role][name] || [0])[0]));
  const before = MODEL.earlier[plan.follows];
  return {
    plan: MODEL.intercept + w.log_budget * size + w.log_budget_sq * size ** 2
      + plan.genres.reduce((sum, g) => sum + (w[`genre:${g}`] || 0), 0)
      + (w[`rating:${plan.rating}`] || 0)
      + mean(months.map((m) => w[`month:${DATA.months[m]}`] || 0)),
    director: (w.director || 0) * record("director"),
    cast: (w.cast || 0) * record("cast"),
    follows: before === undefined ? 0 : w.in_series + w.series * before,
    length: (w.length || 0) * Math.log10(plan.minutes / 110),
  };
};
function estimate(plan) {
  const parts = effects(plan);
  const centre = Object.values(parts).reduce((a, b) => a + b, 0);
  const inMillions = (log) => 10 ** log / 1e6;
  return {
    parts,
    typical: inMillions(centre + quantile(MODEL.misses, 0.5)),
    low: inMillions(centre + quantile(MODEL.misses, 0.1)),
    high: inMillions(centre + quantile(MODEL.misses, 0.9)),
    chance: MODEL.misses.filter((miss) => centre + miss < Math.log10(plan.budget * 1e6)).length / MODEL.misses.length,
  };
}
