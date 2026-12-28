"""Predict worldwide gross from facts known before release.

Three simple methods are trained on older films and tested on newer ones: a
ridge regression, the budget times a usual multiple for the genre, and the 40
most similar films. The browser planner uses the similar films, because it can
show the real films behind each answer. compare_methods.py prints the results.
"""
import csv
import math
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
BUDGETS = BASE / "data" / "IMDb_budgets.csv"
RECENT = BASE / "data" / "recent_films.csv"
CPI = BASE / "data" / "cpi_annual.csv"

BASE_YEAR = 2020          # dollars used in every adjusted figure
LAST_TRAIN_YEAR = 2012    # the model never sees later films
VALIDATION_START = 2009   # last training years, used only to choose alpha
TEST_YEARS = (2013, 2019) # 2020 is left out: cinemas closed that spring
ALPHAS = (0.1, 1.0, 10.0, 100.0, 300.0)
MIN_GENRE_FILMS = 60
SIMILAR_FILMS = 40
CLOSED_YEARS = (2020, 2021) # cinemas were closed or half full, so the planner does not learn from these
RECENT_YEARS = (2022, 2026) # a second test, on films from another source
SIMILAR_FROM = 2000       # older films in the data are mostly the ones people remember

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
RATINGS = ("G", "PG", "PG-13", "R")


def _money(value):
    try:
        amount = float(str(value).replace(",", "").replace("$", ""))
    except (TypeError, ValueError):
        return None
    return amount if math.isfinite(amount) and amount > 0 else None


def load_cpi(path=CPI):
    with open(path, encoding="utf-8", newline="") as handle:
        return {int(row["year"]): float(row["cpi_u"]) for row in csv.DictReader(handle)}


def load_films(path=BUDGETS, cpi=None):
    """Return cleaned films. Films that lost money are kept on purpose."""
    cpi = cpi or load_cpi()
    films, seen, rejected = [], set(), 0
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            title, year = row["Movie"].strip(), int(row["Year"])
            budget, gross = _money(row["Production Budget"]), _money(row["Worldwide Gross"])
            month = row["Release Date"].strip()[:3]
            if not title or (title, year) in seen or not budget or not gross or month not in MONTHS:
                rejected += 1
                continue
            seen.add((title, year))
            factor = cpi[BASE_YEAR] / cpi[year]
            films.append({
                "title": title,
                "year": year,
                "month": MONTHS.index(month),
                "rating": row["Rating"].strip() if row["Rating"].strip() in RATINGS else "Other",
                "genres": [genre.strip() for genre in row["Genre"].split(",") if genre.strip()],
                "budget": budget * factor,
                "gross": gross * factor,
                "multiple": gross / budget,
            })
    return films, rejected


def load_recent(older=(), path=RECENT):
    """Films from Wikidata, released from 2020 on, in the same form. Films already in `older` are left out."""
    known = {(film["title"].casefold(), film["year"]) for film in older}
    films, _ = load_films(path)
    return [film for film in films if (film["title"].casefold(), film["year"]) not in known]


def planner_films():
    """Every film the planner may show or learn from: both files, without the closed years."""
    older, _ = load_films()
    return [film for film in older + load_recent(older) if film["year"] not in CLOSED_YEARS]


def common_genres(films):
    counts = {}
    for film in films:
        for genre in film["genres"]:
            counts[genre] = counts.get(genre, 0) + 1
    return sorted(genre for genre, count in counts.items() if count >= MIN_GENRE_FILMS)


def feature_names(genres):
    # R and January are the reference levels, so they have no column.
    return (["log_budget", "log_budget_sq"] + [f"genre:{g}" for g in genres]
            + [f"rating:{r}" for r in ("G", "PG", "PG-13", "Other")]
            + [f"month:{m}" for m in MONTHS[1:]])


def features(film, genres):
    log_budget = math.log10(film["budget"]) - 7.5
    return ([log_budget, log_budget ** 2] + [float(g in film["genres"]) for g in genres]
            + [float(film["rating"] == r) for r in ("G", "PG", "PG-13", "Other")]
            + [float(film["month"] == m) for m in range(1, 12)])


def fit_ridge(films, genres, alpha):
    x = np.array([features(film, genres) for film in films])
    y = np.array([math.log10(film["gross"]) for film in films])
    x_mean, y_mean = x.mean(axis=0), y.mean()
    centred = x - x_mean
    weights = np.linalg.solve(centred.T @ centred + alpha * np.eye(x.shape[1]), centred.T @ (y - y_mean))
    return {"intercept": float(y_mean - x_mean @ weights), "weights": weights.tolist(), "genres": genres}


def predict_log(model, film):
    return model["intercept"] + sum(w * v for w, v in zip(model["weights"], features(film, model["genres"])))


def score(films, predictions):
    """Error in plain terms: a typical miss of 2.0 means half or double the real figure."""
    errors = np.array([math.log10(film["gross"]) for film in films]) - np.array(predictions)
    actual = np.array([math.log10(film["gross"]) for film in films])
    return {
        "typical_miss_factor": float(10 ** np.median(np.abs(errors))),
        "within_double": float(np.mean(np.abs(errors) <= math.log10(2))),
        "r_squared": float(1 - np.sum(errors ** 2) / np.sum((actual - actual.mean()) ** 2)),
    }


def genre_multiple_baseline(train, films):
    """Budget times the median gross/budget multiple of the film's first genre."""
    overall = float(np.median([film["multiple"] for film in train]))
    by_genre = {}
    for film in train:
        by_genre.setdefault(film["genres"][0], []).append(film["multiple"])
    medians = {g: float(np.median(v)) for g, v in by_genre.items() if len(v) >= 20}
    return [math.log10(film["budget"] * medians.get(film["genres"][0], overall)) for film in films]


def similar_films(films, genre, budget, months=None, count=SIMILAR_FILMS):
    """The films sharing a genre (and release months) that are closest in budget."""
    pool = [f for f in films if f["year"] >= SIMILAR_FROM and genre in f["genres"]
            and (months is None or f["month"] in months)]
    return sorted(pool, key=lambda f: (abs(math.log(f["budget"] / budget)), f["title"], f["year"]))[:count]


def similar_films_test(train, films):
    """Predict each film from its first listed genre. Also check how often losses occur."""
    predictions, expected_loss = [], []
    for film in films:
        multiples = [f["multiple"] for f in similar_films(train, film["genres"][0], film["budget"])]
        predictions.append(math.log10(film["budget"] * float(np.median(multiples))))
        expected_loss.append(sum(m < 1 for m in multiples) / len(multiples))
    return predictions, float(np.mean(expected_loss)), float(np.mean([f["multiple"] < 1 for f in films]))


def train_and_test(films):
    train = [f for f in films if f["year"] <= LAST_TRAIN_YEAR]
    test = [f for f in films if TEST_YEARS[0] <= f["year"] <= TEST_YEARS[1]]
    fitting = [f for f in train if f["year"] < VALIDATION_START]
    validation = [f for f in train if f["year"] >= VALIDATION_START]
    genres = common_genres(train)

    def validation_error(alpha):
        candidate = fit_ridge(fitting, genres, alpha)
        return np.mean([(math.log10(f["gross"]) - predict_log(candidate, f)) ** 2 for f in validation])

    alpha = min(ALPHAS, key=validation_error)
    # The 80% range comes from misses on validation films the candidate never saw.
    candidate = fit_ridge(fitting, genres, alpha)
    misses = [math.log10(f["gross"]) - predict_log(candidate, f) for f in validation]
    low, high = (float(v) for v in np.quantile(misses, [0.1, 0.9]))

    model = fit_ridge(train, genres, alpha)
    predictions = [predict_log(model, f) for f in test]
    inside = [p + low <= math.log10(f["gross"]) <= p + high for f, p in zip(test, predictions)]
    similar, expected_loss, actual_loss = similar_films_test(train, test)
    average = float(np.mean([math.log10(f["gross"]) for f in train]))
    return {
        **model,
        "alpha": alpha,
        "range_low": low,
        "range_high": high,
        "train_films": len(train),
        "test_films": len(test),
        "test_years": list(TEST_YEARS),
        "results": {
            "model": score(test, predictions),
            "genre_multiple": score(test, genre_multiple_baseline(train, test)),
            "similar_films": score(test, similar),
            "average_film": score(test, [average] * len(test)),
        },
        "similar_expected_loss": expected_loss,
        "similar_actual_loss": actual_loss,
        "range_coverage": float(np.mean(inside)),
    }
