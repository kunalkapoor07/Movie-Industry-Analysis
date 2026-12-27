"""Estimate a film's gross from its plan and from what its people made before.

A straight-line model on a log scale, so every part of an estimate can be shown.
A person's record is how far their earlier films beat or missed the estimate from
budget, genre, rating and month alone. Records only use films released at least
three months earlier. Run this file to print the tests and write docs/model.js.
"""
import csv
import json
import math
import re
from collections import defaultdict
from datetime import datetime

import numpy as np

import movie_model
from movie_model import BASE, BUDGETS

FIRST_YEAR = 1985        # the oldest films in the data are mostly famous ones
WAIT_DAYS = 90           # a film's result is known about three months after release
SHRINK = 3               # one or two films say little about a person, so pull records toward zero
BASE_ALPHA = 30.0
HUBER = 0.25             # misses beyond this (about 1.8 times) count less, so flops do not steer the fit
PARTS = {"director": ("director",), "cast": ("cast",), "series": ("in_series", "series"), "length": ("length",)}
CHOICES = {"plan only": (), "plan and length": ("length",), "plan and people": ("director", "cast"),
           "plan, people and series": ("director", "cast", "series"),
           "everything": ("director", "cast", "series", "length")}
OUTPUT = BASE / "docs" / "model.js"


def series_name(title):
    """The shared part of a title: "Toy Story 3" and "Toy Story" both give "toy story"."""
    name = re.split(r"[:\-\u2013]| part | chapter | episode |\b\d+\b|\b[ivx]{2,}\b", title.lower())[0].strip()
    name = re.sub(r"^(the|a) ", "", name)
    return name if len(name) > 3 else None


def load():
    """Films in release order, with length, director and lead actors added."""
    films, _ = movie_model.load_films()
    extra, people = {}, {}
    with open(BUDGETS, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            extra.setdefault((row["Movie"].strip(), int(row["Year"])), row)
    for role in ("Directors", "Actors"):
        with open(BASE / "data" / f"{role}_Table.csv", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                names = people.setdefault((row["Movie"].strip(), int(row["Year"])), {}).setdefault(role, [])
                if row["value"].strip() not in names:
                    names.append(row["value"].strip())
    for film in films:
        key = (film["title"], film["year"])
        film["released"] = datetime.strptime(extra[key]["Release Date"], "%b %d, %Y")
        film["minutes"] = float(extra[key]["Runtime"] or 0) or None
        film["directors"] = people.get(key, {}).get("Directors", [])
        film["actors"] = people.get(key, {}).get("Actors", [])
    return sorted(films, key=lambda film: (film["released"], film["title"]))


def shrunk(values):
    return sum(values) / (len(values) + SHRINK)


def add_records(films, base):
    """Set each film's record features from earlier films only. Return what is known at the end."""
    people, series, waiting = defaultdict(list), {}, []

    def learn(film):
        surprise = math.log10(film["gross"]) - movie_model.predict_log(base, film)
        for role in ("directors", "actors"):
            for name in film[role]:
                people[role, name].append(surprise)
        if series_name(film["title"]):
            series[series_name(film["title"])] = surprise

    for film in films:
        while waiting and (film["released"] - waiting[0]["released"]).days > WAIT_DAYS:
            learn(waiting.pop(0))
        before = series.get(series_name(film["title"]))
        film["record"] = {
            "director": float(np.mean([shrunk(people[("directors", n)]) for n in film["directors"]] or [0])),
            "cast": float(np.mean([shrunk(people[("actors", n)]) for n in film["actors"]] or [0])),
            "in_series": float(before is not None),
            "series": before or 0.0,
            "length": math.log10(film["minutes"] / 110) if film["minutes"] else 0.0,
        }
        waiting.append(film)
    for film in waiting:
        learn(film)
    return people


def columns(parts):
    return [name for part in parts for name in PARTS[part]]


def inputs(film, genres, parts):
    return movie_model.features(film, genres) + [film["record"][name] for name in columns(parts)]


def fit(films, genres, parts):
    """Least squares that gives large misses less weight (Huber), solved by repeated weighting."""
    x = np.array([inputs(f, genres, parts) for f in films])
    y = np.array([math.log10(f["gross"]) for f in films])
    x = np.column_stack([np.ones(len(x)), x])
    penalty = np.eye(x.shape[1]) * 1.0
    penalty[0, 0] = 0
    importance = np.ones(len(y))
    for _ in range(50):
        weighted = x * importance[:, None]
        weights = np.linalg.solve(weighted.T @ x + penalty, weighted.T @ y)
        importance = HUBER / np.maximum(np.abs(y - x @ weights), HUBER)
    return weights


def predict(weights, films, genres, parts):
    return np.array([weights[0] + np.dot(weights[1:], inputs(f, genres, parts)) for f in films])


def between(films, first, last):
    return [f for f in films if first <= f["year"] <= last]


def train(films, last):
    """Fit every choice of inputs on films up to `last`. Record features are recomputed to match."""
    seen = between(films, FIRST_YEAR, last)
    genres = movie_model.common_genres([f for f in films if f["year"] <= last])
    base = movie_model.fit_ridge([f for f in films if f["year"] <= last], genres, BASE_ALPHA)
    people = add_records(films, base)
    return genres, base, people, {name: fit(seen, genres, parts) for name, parts in CHOICES.items()}


def actual(films):
    return np.array([math.log10(f["gross"]) for f in films])


def chance_below_cost(prediction, budget, misses):
    """Share of past misses that would put this film's gross under its budget."""
    return float(np.mean(prediction + misses < math.log10(budget)))


def test(films):
    """Choose the inputs on 2009 to 2012, then score that choice once on 2013 to 2019."""
    first_test, last_test = movie_model.TEST_YEARS
    cut = movie_model.VALIDATION_START
    genres, _, _, fitted = train(films, cut - 1)
    check = between(films, cut, movie_model.LAST_TRAIN_YEAR)
    tried = {name: predict(fitted[name], check, genres, parts) for name, parts in CHOICES.items()}
    chosen = min(CHOICES, key=lambda name: np.mean(np.abs(tried[name] - actual(check))))
    misses = actual(check) - tried[chosen]
    low, high = np.quantile(misses, [0.1, 0.9])

    genres, _, _, fitted = train(films, movie_model.LAST_TRAIN_YEAR)
    later = between(films, first_test, last_test)
    truth = actual(later)
    results = {name: movie_model.score(later, predict(fitted[name], later, genres, parts)) for name, parts in CHOICES.items()}
    predictions = predict(fitted[chosen], later, genres, CHOICES[chosen])
    earlier = [f for f in films if f["year"] <= movie_model.LAST_TRAIN_YEAR]
    baseline = np.array(movie_model.genre_multiple_baseline(earlier, later))

    told = np.array([chance_below_cost(p, f["budget"], misses) for p, f in zip(predictions, later)])
    lost = np.array([f["multiple"] < 1 for f in later])
    usual = float(np.mean([f["multiple"] < 1 for f in earlier]))
    order = np.array_split(np.argsort(told, kind="stable"), 4)
    ours, theirs = np.abs(predictions - truth), np.abs(baseline - truth)
    draw = np.random.default_rng(1).integers(0, len(later), (4000, len(later)))
    gain = np.mean(ours[draw] <= math.log10(2), axis=1) - np.mean(theirs[draw] <= math.log10(2), axis=1)
    return {
        "chosen": chosen,
        "test_films": len(later),
        "results": results,
        "baseline": movie_model.score(later, baseline),
        "gain_within_double": [float(v) for v in np.quantile(gain, [0.025, 0.975])],
        "range_held": float(np.mean((predictions + low <= truth) & (truth <= predictions + high))),
        "loss_groups": [{"told": float(told[g].mean()), "lost": float(lost[g].mean()), "films": len(g)} for g in order],
        "brier": float(np.mean((told - lost) ** 2)),
        "brier_usual_rate": float(np.mean((usual - lost) ** 2)),
    }


def for_browser(films):
    """Refit on every film to 2019. The range comes from the misses on the 2013 to 2019 test."""
    result = test(films)
    parts = CHOICES[result["chosen"]]
    genres, _, _, fitted = train(films, movie_model.LAST_TRAIN_YEAR)
    later = between(films, *movie_model.TEST_YEARS)
    misses = np.sort(actual(later) - predict(fitted[result["chosen"]], later, genres, parts))

    genres, base, people, fitted = train(films, movie_model.TEST_YEARS[1])
    names = movie_model.feature_names(genres) + columns(parts)
    weights = dict(zip(names, (round(float(w), 5) for w in fitted[result["chosen"]][1:])))

    def records(role):
        return {name: [round(shrunk(v), 3), len(v)] for (kind, name), v in sorted(people.items()) if kind == role and len(v) >= 2}

    surprises = {f"{f['title']} ({f['year']})": round(math.log10(f["gross"]) - movie_model.predict_log(base, f), 3)
                 for f in films if f["year"] >= movie_model.SIMILAR_FROM}
    return {"intercept": round(float(fitted[result["chosen"]][0]), 5), "weights": weights, "genres": genres,
            "misses": [round(float(m), 3) for m in misses], "directors": records("directors"),
            "actors": records("actors"), "earlier": surprises,
            "test": {"films": result["test_films"], "held": round(result["range_held"], 3),
                     "within_double": round(result["results"][result["chosen"]]["within_double"], 3),
                     "miss": round(result["results"][result["chosen"]]["typical_miss_factor"], 2),
                     "loss_groups": [{k: round(v, 3) for k, v in g.items()} for g in result["loss_groups"]]}}


if __name__ == "__main__":
    data = load()
    print(json.dumps(test(data), indent=2))
    text = json.dumps(for_browser(data), ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    OUTPUT.write_text(f"const MODEL = {text};\n", encoding="utf-8")
