# Movie Industry Analysis

Which films grossed less than they cost, and would yours? An analysis of 3,769 films, with a planner that compares a film idea to the real films most like it.

**[Open the live planner](https://kunalkapoor07.github.io/Movie-Industry-Analysis/)**

![The planner showing 40 horror films similar to a $9.5M idea](images/planner.png)

## What the data says

For 2,745 films released from 2000 to 2019, in 2020 dollars:

- **One in four grossed less worldwide than its production budget.** The typical film grossed 2.1 times its budget.
- **The largest films were the safest.** 14% of films over $100M fell short, against 29% of films under $5M.
- **Horror was the best value.** The typical horror film cost $16M and grossed 3.1 times that. Animation fell short least often (10%) but typically cost $101M.
- **September and October were the weakest months.** About a third of those releases fell short.
- **An actor's past gains barely predicted later ones.** Across 198 actors the rank correlation was 0.14.

These are patterns, not causes. Studios choose a film's budget and month because of what they expect it to earn.

## How well can gross be predicted?

Three methods were trained on 2,830 films released up to 2012 and tested on 928 films from 2013 to 2019.

| Method | Typical miss | Within double or half | R² |
|---|---:|---:|---:|
| Budget × usual multiple for the genre | ×2.00 | 49.9% | 0.52 |
| Ridge regression (budget, genre, rating, month) | ×2.04 | 48.8% | 0.50 |
| 40 most similar films | ×2.07 | 48.1% | 0.51 |
| Same guess for every film | ×3.04 | 34.6% | -0.01 |

The regression did **not** beat the simple genre multiple. The planner uses similar films because they are about as accurate and you can see the films behind the answer. All three are rough: a typical miss of ×2 means the real gross was half or double the estimate. The similar films expected 27.6% of the test films to fall short, and 21.4% did.

## First conclusions, checked again

| First conclusion | Now |
|---|---|
| Budget $82M for an 80% margin | Does not hold. It came from the 25 most profitable films. |
| Animation, adventure and sci-fi earn the most | Holds. They also fall short least often, along with family films. |
| Release most films in summer | Partly holds. January does as well. |
| Hire actors with high past profits | Does not hold. |
| Spend $35M to win an Oscar | Not supported. The awards file is almost entirely winning films. |
| PG-13 is the best rating outside animation | Partly holds. PG does as well. |
| Aim for a 66% margin per film | Does not hold for a new studio. It described the 25 leading ones. |
| Copy Disney and open in 3,818 cinemas | Not supported. It rests on 66 films. |

The first analysis is in [notebook/](notebook/README.md).

## Run it

Open `docs/index.html` in a browser. Nothing needs installing.

```bash
pip install -r requirements-dev.txt
python compare_methods.py                  # the prediction test above
python generate_dashboard_data.py          # rebuild docs/data.js
python analyze.py                          # yearly totals from SQL
python -m unittest discover -s tests -v    # needs Google Chrome and Python 3.12+
```

| File | Job |
|---|---|
| `movie_model.py` | Cleans the films, adjusts for inflation, trains and tests the methods |
| `findings.py` | Works out every number in the story |
| `docs/` | The planner and story, in plain JavaScript |
| `tests/` | Data checks, and a Chrome test that the page picks the same films as Python |

## Data and limits

- The film files in `data/` were collected for the original project from The Numbers, IMDb, Box Office Mojo, Moviefone and Wikipedia. They have not been refreshed since 2020, and their owners' terms apply.
- `data/cpi_annual.csv` holds yearly averages of the US consumer price index (CPI-U) from the Bureau of Labor Statistics, through [datasets/cpi-us](https://github.com/datasets/cpi-us).
- Films without a published budget are missing. Those are often small films, so real loss rates are probably higher.
- Cinemas keep a share of the gross, and marketing is not in the budget. A film usually needs well over its budget to make a profit.
