"""Regenerate the browser dashboard data from the repository's source file."""
import json
from pathlib import Path
from analyze import analyze
base=Path(__file__).resolve().parent
source=base/'IMDb_budgets.csv'
if __name__=='__main__':
    (base/'docs'/'data.js').write_text('const DATA = '+json.dumps(analyze(source),ensure_ascii=True,separators=(',',':'))+';\n',encoding='utf-8')
