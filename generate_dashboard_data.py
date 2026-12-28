"""Write docs/data.js: the films for the planner and the numbers for the story."""
import json

import findings
import movie_model

OUTPUT = movie_model.BASE / "docs" / "data.js"


def build():
    films, _ = movie_model.load_films()
    recent = [f for f in movie_model.planner_films() if f["year"] >= movie_model.SIMILAR_FROM]
    genres = movie_model.common_genres(recent)
    # Dollars are rounded to thousands so the page stays small.
    rows = [[f["title"], f["year"], f["month"], [genres.index(g) for g in f["genres"] if g in genres],
             round(f["budget"] / 1000), round(f["gross"] / 1000)] for f in recent]
    return {"genres": genres, "months": movie_model.MONTHS, "similar": movie_model.SIMILAR_FILMS,
            "films": rows, "findings": findings.build(films)}


if __name__ == "__main__":
    text = json.dumps(build(), ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    OUTPUT.write_text(f"const DATA = {text};\n", encoding="utf-8")
