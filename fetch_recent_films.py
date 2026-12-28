"""Collect films from 2020 on with a published budget and worldwide gross, from Wikidata (CC0).

Writes data/recent_films.csv. Run it again to add newer films and corrected figures.
"""
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from movie_model import BASE, RATINGS

OUTPUT = BASE / "data" / "recent_films.csv"
ENDPOINT = "https://query.wikidata.org/sparql"
AGENT = "movie-industry-analysis/1.0 (portfolio project; github.com)"
FIRST_YEAR = 2020
COLUMNS = ("Wikidata", "Movie", "Year", "Rating", "Runtime", "Genre", "Release Date", "Directors", "Actors",
           "Production Budget", "Worldwide Gross")
# Wikidata has hundreds of genre labels. These words sort them into the genres of the older film file.
GENRES = (("Animation", ("animated", "animation", "anime")), ("Adventure", ("adventure", "swashbuckler")),
          ("Action", ("action", "superhero", "martial arts", "spy", "heist")), ("Comedy", ("comedy", "comedic")),
          ("Crime", ("crime", "gangster", "heist")), ("Biography", ("biographical", "biopic")),
          ("Horror", ("horror", "slasher", "zombie")), ("Sci-Fi", ("science fiction", "dystopian", "kaiju")),
          ("Fantasy", ("fantasy", "fairy tale")), ("Mystery", ("mystery", "whodunit")),
          ("Thriller", ("thriller",)), ("Romance", ("romance", "romantic")), ("Family", ("family", "children")),
          ("Musical", ("musical",)), ("War", ("war film", "anti-war")), ("Western", ("western",)),
          ("Sport", ("sport",)), ("History", ("historical", "period")), ("Drama", ("drama",)))

FILMS = """SELECT DISTINCT ?film WHERE {
  ?film wdt:P31/wdt:P279* wd:Q11424 ; wdt:P2130 [] ; wdt:P2142 [] ; wdt:P577 ?day .
  FILTER(?day >= "%d-01-01T00:00:00Z"^^xsd:dateTime)
}"""
# One query for each kind of fact keeps the answers small.
FACTS = {
    "name": '?film rdfs:label ?v . FILTER(LANG(?v) IN ("en", "mul"))',
    "genre": '?film wdt:P136/rdfs:label ?v . FILTER(LANG(?v) IN ("en", "mul"))',
    "rating": '?film wdt:P1657/rdfs:label ?v . FILTER(LANG(?v) IN ("en", "mul"))',
    "director": '?film wdt:P57/rdfs:label ?v . FILTER(LANG(?v) IN ("en", "mul"))',
    "minutes": "?film p:P2047/psn:P2047/wikibase:quantityAmount ?v .",
    "budget": "?film p:P2130 ?s . ?s a wikibase:BestRank ; psv:P2130 [wikibase:quantityAmount ?v ; wikibase:quantityUnit wd:Q4917] .",
    "gross": "?film p:P2142 ?s . ?s a wikibase:BestRank ; psv:P2142 [wikibase:quantityAmount ?v ; wikibase:quantityUnit wd:Q4917] . OPTIONAL { ?s pq:P3005 ?q }",
    "actor": '?film p:P161 ?s . ?s ps:P161/rdfs:label ?v . FILTER(LANG(?v) IN ("en", "mul")) OPTIONAL { ?s pq:P1545 ?q }',
    "day": "?film p:P577 ?s . ?s a wikibase:BestRank ; psv:P577 [wikibase:timeValue ?v ; wikibase:timePrecision 11] . OPTIONAL { ?s pq:P291 ?q }",
}
WORLD, USA = "Q13780930", "Q30"


def ask(query):
    body = urllib.parse.urlencode({"query": query, "format": "json"}).encode()
    request = urllib.request.Request(ENDPOINT, body, {"User-Agent": AGENT, "Accept": "application/sparql-results+json"})
    for wait in (5, 20, 60, None):      # the service is shared and sometimes busy
        try:
            with urllib.request.urlopen(request, timeout=90) as answer:
                found = json.load(answer)["results"]["bindings"]
            break
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or wait is None:
                raise
            time.sleep(wait)
    return [{k: v["value"].rsplit("/entity/", 1)[-1] for k, v in row.items()} for row in found]


def pick(rows, first_choice):
    """Values for the wanted place, or values given for no place. Never figures for one other country."""
    return [r["v"] for r in rows if r.get("q") == first_choice] or [r["v"] for r in rows if "q" not in r]


def genres_from(labels):
    text = [label.lower() for label in labels]
    found = [name for name, words in GENRES if any(word in label for label in text for word in words)]
    return sorted(found[:3])      # the older file also lists up to three, in alphabetical order


def tidy(film, facts):
    """One row, or None when a figure the planner needs is missing."""
    budget = sorted(float(r["v"]) for r in facts["budget"])
    gross = [float(v) for v in pick(facts["gross"], WORLD)]
    days = sorted(pick(facts["day"], USA) or [r["v"] for r in facts["day"]])
    genres = genres_from(r["v"] for r in facts["genre"])
    if not (budget and gross and days and genres and facts["name"]) or int(days[0][:4]) < FIRST_YEAR:
        return None
    released = date.fromisoformat(days[0][:10])
    ratings = [name for name in RATINGS for r in facts["rating"] if r["v"].split(" ")[0] == name or r["v"] == f"{name} rating"]
    cast = sorted(facts["actor"], key=lambda r: int(r["q"]) if r.get("q", "").isdigit() else 999)
    minutes = [float(r["v"]) / 60 for r in facts["minutes"]]
    unique = lambda rows: list({r["v"].casefold(): r["v"] for r in rows}.values())
    return dict(zip(COLUMNS, (
        film, facts["name"][0]["v"], released.year, ratings[-1] if ratings else "", round(max(minutes)) if minutes else "",
        ", ".join(genres), f"{released:%b %d, %Y}", "|".join(unique(facts["director"])), "|".join(unique(cast)[:4]),
        round(budget[len(budget) // 2]), round(max(gross)))))


def collect():
    films = [row["film"] for row in ask(FILMS % FIRST_YEAR)]
    facts = {film: defaultdict(list) for film in films}
    jobs = [(name, films[at:at + 60]) for name in FACTS for at in range(0, len(films), 60)]

    def look_up(job):
        chosen = " ".join(f"wd:{film}" for film in job[1])
        return ask(f"SELECT DISTINCT ?film ?v ?q WHERE {{ VALUES ?film {{ {chosen} }} {FACTS[job[0]]} }}")

    with ThreadPoolExecutor(3) as pool:      # the service allows five at a time
        for (name, _), rows in zip(jobs, pool.map(look_up, jobs)):
            for row in rows:
                facts[row["film"]][name].append(row)
    rows = [row for row in (tidy(film, facts[film]) for film in films) if row]
    return sorted(rows, key=lambda row: (row["Year"], row["Movie"], row["Wikidata"]))


if __name__ == "__main__":
    found = collect()
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS)
        writer.writeheader()
        writer.writerows(found)
    print(f"{len(found)} films saved")
