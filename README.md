# Movie Industry Analysis

Would your film idea make its money back? An analysis of 3,961 films up to 2026, with a planner that estimates worldwide gross from the plan, the people making it and any film it follows.

**[Open the live planner](https://movie-industry-analysis.vercel.app)**

![The planner estimating a $20M horror film, with what each detail changes and the 40 most similar films](images/planner.png)

## What the data says

For 2,745 films released from 2000 to 2019, in 2020 dollars:

- **One in four grossed less worldwide than its production budget.** The typical film grossed 2.1 times its budget.
- **The largest films were the safest.** 14% of films over $100M fell short, against 29% of films under $5M.
- **Horror was the best value.** The typical horror film cost $16M and grossed 3.1 times that. Animation fell short least often (10%) but typically cost $101M.
- **September and October were the weakest months.** About a third of those releases fell short.
- **Losses jumped in 2020 and 2021, then came back down.** 44% of 73 films fell short in those years, and 23% of 130 films since.
- **An actor's past dollar gains barely predicted later ones.** Across 198 actors the rank correlation was 0.14. How far their films beat what the budget and genre would suggest is a better guide, and helps a little.

These are patterns, not causes. Studios choose a film's budget and month because of what they expect it to earn.

## How well can gross be predicted?

Every method was scored on the same 928 films from 2013 to 2019, using only films released up to 2012. The inputs for the planner's estimate were chosen on films from 2009 to 2012, before looking at that test.

| Method | Typical miss | Within double or half | R² |
|---|---:|---:|---:|
| **Planner's estimate:** plan, length, people and series | ×1.90 | 53.6% | 0.54 |
| The same without people, series or length | ×1.96 | 51.0% | 0.52 |
| Budget × usual multiple for the genre | ×2.00 | 49.9% | 0.52 |
| 40 most similar films | ×2.07 | 48.1% | 0.51 |
| Same guess for every film | ×3.04 | 34.6% | -0.01 |

- The gain over the simple genre multiple is real but small: 0.8 to 6.4 points more films within double or half (95% range from resampling films).
- The "four in five" range held 76% of the time, so it is slightly too narrow.
- Split into four equal groups by the chance of loss they were given, films averaged 10%, 17%, 22% and 34%. The shares that did gross less than they cost were 13%, 15%, 26% and 31%.

**Checked again on newer films.** The planner was then tried, with nothing changed since 2019, on 130 films from 2022 to 2026 taken from another source:

| 2022 to 2026 | Typical miss | Within double or half | R² |
|---|---:|---:|---:|
| **Planner's estimate** | ×1.83 | 54.6% | 0.61 |
| Budget × usual multiple for the genre | ×2.08 | 49.2% | 0.60 |

It held up as well as before. With 130 films the lead over the genre multiple could still be chance (-2.3 to 13.1 points, 95% range). For 73 films from 2020 and 2021 neither method did well (×2.28 and ×2.39), so the planner does not learn from those years.

Box office is hard to predict from a plan. The planner shows a range, a chance and the real films nearby, and lists how much each detail moved the estimate.

A person's record is how far their earlier films beat or missed the estimate from budget, genre, rating and month. It only counts films released at least three months before, and it is pulled toward zero when there are few.

## First conclusions, checked again

| First conclusion | Now |
|---|---|
| Budget $82M for an 80% margin | Does not hold. It came from the 25 most profitable films. |
| Animation, adventure and sci-fi earn the most | Holds. They also fall short least often, along with family films. |
| Release most films in summer | Partly holds. January does as well. |
| Hire actors with high past profits | Does not hold for dollar gains. Records adjusted for budget and genre help a little. |
| Spend $35M to win an Oscar | Not supported. The awards file is almost entirely winning films. |
| PG-13 is the best rating outside animation | Partly holds. PG does as well. |
| Aim for a 66% margin per film | Does not hold for a new studio. It described the 25 leading ones. |
| Copy Disney and open in 3,818 cinemas | Not supported. It rests on 66 films. |

The first analysis is in [notebook/](notebook/README.md).

## Run it

Open `docs/index.html` in a browser. Nothing needs installing.

```bash
pip install -r requirements-dev.txt
python fetch_recent_films.py               # collect newer films from Wikidata
python estimator.py                        # test the estimate and rebuild docs/model.js
python compare_methods.py                  # the simpler methods
python generate_dashboard_data.py          # rebuild docs/data.js
python analyze.py                          # yearly totals from SQL
python -m unittest discover -s tests -v    # needs Google Chrome and Python 3.12+
```

| File | Job |
|---|---|
| `movie_model.py` | Cleans the films, adjusts for inflation, trains and tests the methods |
| `fetch_recent_films.py` | Collects films from 2020 on, with budget and worldwide gross, from Wikidata |
| `estimator.py` | Builds the records, fits and tests the planner's estimate |
| `findings.py` | Works out every number in the story |
| `docs/` | The planner and story, in plain JavaScript |
| `tests/` | Data checks, and a Chrome test that the page picks the same films as Python |

## Data and limits

- The film files in `data/` were collected for the original project from The Numbers, IMDb, Box Office Mojo, Moviefone and Wikipedia. They stop in early 2020, and their owners' terms apply.
- `data/recent_films.csv` holds 194 films (two are also in the older file) from 2020 to 2026 from [Wikidata](https://www.wikidata.org/) (CC0). Only films with both a budget and a worldwide gross in dollars are included, so many are missing. Volunteers enter the figures, and films from late 2026 may still be earning.
- `data/cpi_annual.csv` holds yearly averages of the US consumer price index (CPI-U) from the Bureau of Labor Statistics, through [datasets/cpi-us](https://github.com/datasets/cpi-us). 2025 and 2026 are averages of the eleven months available.
- Films without a published budget are missing. Those are often small films, so real loss rates are probably higher.
- A film counts as part of a series when it shares its name with an earlier one, so a few unrelated films with the same title are included.
- Cinemas keep a share of the gross, and marketing is not in the budget. A film usually needs well over its budget to make a profit.
