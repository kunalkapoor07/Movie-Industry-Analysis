"""Reproducible box-office analysis using the repository's budget dataset."""
import argparse
import csv
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path

def number(value):
    try:
        n = float(str(value).replace(',', '').replace('$',''))
        return n if math.isfinite(n) and n >= 0 else None
    except (ValueError, TypeError):
        return None

def analyze(path):
    with open(path,encoding='utf-8-sig',newline='') as f, closing(sqlite3.connect(":memory:")) as db:
        db.execute('CREATE TABLE films (title TEXT, year TEXT, budget REAL, gross REAL, domestic REAL)')
        rejected=0; seen=set()
        for r in csv.DictReader(f):
            key=(r['Movie'].strip(),r['Year'].strip())
            budget,gross=number(r['Production Budget']),number(r['Worldwide Gross'])
            if not key[0] or key in seen or budget is None or gross is None or budget<=0 or gross<=0:
                rejected+=1; continue
            seen.add(key)
            db.execute('INSERT INTO films VALUES (?,?,?,?,?)', (*key,budget,gross,number(r.get('Domestic Gross'))))
        db.row_factory=sqlite3.Row
        summary=dict(db.execute('SELECT COUNT(*) AS films, SUM(budget) AS production_budget, SUM(gross) AS worldwide_gross, SUM(gross-budget) AS gross_minus_budget, AVG(CASE WHEN gross>=budget THEN 1.0 ELSE 0.0 END) AS share_gross_at_least_budget FROM films').fetchone())
        annual=[dict(x) for x in db.execute('SELECT year, COUNT(*) AS films, SUM(gross-budget) AS gross_minus_budget, SUM(gross)/SUM(budget) AS gross_to_budget_ratio FROM films GROUP BY year ORDER BY year')]
        top=[dict(x) for x in db.execute('SELECT title,year,budget,gross,gross-budget AS gross_minus_budget FROM films ORDER BY gross_minus_budget DESC LIMIT 10')]
        # Multipliers model a hypothetical studio share of worldwide box-office and a separate
        # multiplier on production budget for other costs. They are not industry estimates.
        sensitivity=[{'gross_share':share,'cost_multiplier':cost,'aggregate_scenario_surplus':db.execute('SELECT SUM(gross*?-budget*?) FROM films',(share,cost)).fetchone()[0]} for share in (.4,.5,.6) for cost in (1.,1.25,1.5)]
        return {'summary':summary,'rows_rejected_or_duplicate':rejected,'annual':annual,'top_by_gross_minus_budget':top,'hypothetical_sensitivity':sensitivity}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=Path(__file__).parent/'data'/'IMDb_budgets.csv')
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    result=json.dumps(analyze(a.input),indent=2,allow_nan=False)
    if a.output: a.output.write_text(result+'\n',encoding='utf-8')
    else: print(result)
if __name__=='__main__': main()
