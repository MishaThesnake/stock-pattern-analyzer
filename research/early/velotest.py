"""All strategies side by side: win rate, expectancy, earlier vs later period, and profitable months."""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd, json
from concurrent.futures import ProcessPoolExecutor
from backtest import job, load, PK
from falcon.velotrade import NAMES
big = dict(max_open=999, risk=.0001)
if __name__ == '__main__':
    load(); load(True); J = []
    for s in ['v_'+x for x in NAMES] + ['trend', 'kote', 'rsi2dip']:
        for cls, w in [('stock', 'broad'), ('stock', 'ftmo'), ('metal', 'ftmo'), ('index', 'ftmo'), ('crypto', 'ftmo')]:
            if s == 'rsi2dip' and cls != 'stock': continue
            J.append(((s, f'{cls}{"*" if w == "broad" else ""}'), w, {cls: (s,)}, '2023-07-01' if cls == 'stock' else '2006-01-01', '2026-12-18', big, 0, 1))
    with ProcessPoolExecutor(8) as ex: R = list(ex.map(job, J))
    rows = []; 
    for (s, m), _, _, t in R:
        if not len(t): continue
        cut = pd.Timestamp('2025-10-01' if 'stock' in m else '2020-01-01'); e, l = t[t.entry_date < cut].R, t[t.entry_date >= cut].R
        rows.append(dict(strat=s, market=m, n=len(t), win=100*(t.R > 0).mean(), avgR=t.R.mean(), se=t.R.std()/len(t)**.5, early=e.mean(), late=l.mean(), n_late=len(l), days=(t.exit_date-t.entry_date).dt.days.median()))
    pd.concat([t[['strat', 'cls', 'R']] for (s, m), _, _, t in R if m != 'stock' and s in ('trend', 'kote', 'rsi2dip')]).round(4).to_csv('reports/backtest_R.csv', index=False)
    d = pd.DataFrame(rows).round(2); print('* = all ~500 S&P stocks; plain stock = FTMO names only'); print(d.to_string(index=False)); d.to_csv('reports/strategy_table.csv', index=False)
