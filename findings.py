"""Work out every number in the story from the data, so none is typed by hand."""
import csv
import math
from statistics import correlation, median

import movie_model

FIRST, LAST = 2000, 2019
TIERS = ((0, 5), (5, 20), (20, 50), (50, 100), (100, math.inf))
MIN_FILMS = 60
CAREER_SPLIT = 2009
MIN_CREDITS = 4


def measures(films):
    return {
        "films": len(films),
        "multiple": round(median(f["multiple"] for f in films), 3),
        "lost": round(sum(f["multiple"] < 1 for f in films) / len(films), 4),
        "budget": round(median(f["budget"] for f in films) / 1e6, 1),
    }


def by_budget(films):
    rows = []
    for low, high in TIERS:
        name = f"Over ${low}M" if high == math.inf else f"${low}M to ${high}M" if low else f"Under ${high}M"
        rows.append({"label": name, **measures([f for f in films if low < f["budget"] / 1e6 <= high])})
    return rows


def by_genre(films):
    genres = sorted({g for f in films for g in f["genres"]})
    groups = {g: [f for f in films if g in f["genres"]] for g in genres}
    rows = [{"label": g, **measures(group)} for g, group in groups.items() if len(group) >= MIN_FILMS]
    return sorted(rows, key=lambda row: row["lost"])


def by_month(films):
    return [{"label": name, **measures([f for f in films if f["month"] == number])}
            for number, name in enumerate(movie_model.MONTHS)]


def by_year(films):
    return [{"label": str(year), **measures([f for f in films if f["year"] == year])}
            for year in range(FIRST, LAST + 1)]


def career_carry_over(path=movie_model.BASE / "data" / "Actors_Table.csv", cpi=None):
    """Did actors with a high average gain to 2009 also have one from 2010 to 2019?"""
    cpi = cpi or movie_model.load_cpi()
    careers, seen = {}, set()
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            year = int(row["Year"])
            budget, gross = float(row["Production Budget"]), float(row["Worldwide Gross"])
            key = (row["Movie"], year, row["value"])
            if key in seen or budget <= 0 or gross <= 0 or year > LAST:
                continue
            seen.add(key)
            gain = (gross - budget) * cpi[movie_model.BASE_YEAR] / cpi[year] / 1e6
            careers.setdefault(row["value"], ([], []))[year > CAREER_SPLIT].append(gain)
    pairs = [(sum(before) / len(before), sum(after) / len(after))
             for before, after in careers.values() if min(len(before), len(after)) >= MIN_CREDITS]
    pairs.sort()
    quarter = len(pairs) // 4
    return {
        "actors": len(pairs),
        "rank_correlation": round(correlation(*zip(*pairs), method="ranked"), 2),
        "top_before": round(median(b for b, _ in pairs[-quarter:])),
        "top_after": round(median(a for _, a in pairs[-quarter:])),
        "all_after": round(median(a for _, a in pairs)),
    }


def build(films):
    recent = [f for f in films if FIRST <= f["year"] <= LAST]
    return {"overall": measures(recent), "budget": by_budget(recent), "genre": by_genre(recent),
            "month": by_month(recent), "year": by_year(recent), "careers": career_carry_over()}
