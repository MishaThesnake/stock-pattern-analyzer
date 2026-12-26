"""Odds of passing both FTMO phases within 1, 2, 4 and 12 months, starting fresh every 2 weeks."""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from backtest import load
from falcon.engine import signals, run, stats
from falcon.ftmo import challenge
from falcon.velotrade import NAMES
V = tuple('v_'+x for x in NAMES); T = pd.Timestamp; END = T('2026-12-18')
P = {'Page: all six, all markets': {k: V for k in ('stock', 'metal', 'index', 'crypto')},
     'Page: pullback, metals+crypto': {k: ('v_pullback',) for k in ('metal', 'crypto')},
     'High win rate: stock dips': {'stock': ('kote', 'rsi2dip')},
     'Trend, metals+crypto': {k: ('trend',) for k in ('metal', 'crypto')},
     'Trend+pullback, metals+crypto': {k: ('trend', 'v_pullback') for k in ('metal', 'crypto')},
     'Trend metals+crypto + stock dips': {'metal': ('trend',), 'crypto': ('trend',), 'stock': ('kote', 'rsi2dip')},
     'Original portfolio': {'stock': ('trend', 'rsi2dip', 'kote'), **{k: ('trend', 'kote') for k in ('metal', 'index', 'crypto')}}}
B = None
def job(a):
    global B
    B = B or load(); name, risk, first = a; b = {k: v for k, v in B.items() if v.cls in P[name]}; sig = signals(b, P[name])
    dates = sorted(set().union(*[x.idx for x in b.values()])); c, t = run(b, sig, T(first), END, risk=risk); s = stats(c, t)
    starts = pd.date_range(first, END - pd.Timedelta(days=30), freq='14D')
    r = [(d, *challenge(b, sig, dates, d, min(365, (END-d).days), risk=risk)) for d in starts]
    o = dict(setup=name, since=first[:4], risk=f'{risk:.1%}', **s)
    for m in (30, 60, 120, 365):
        x = [q for q in r if (END-q[0]).days >= m]; o[f'p{m}'] = round(100*np.mean([q[1] == 'pass' and q[2] <= m for q in x]))
        if m in (60, 365): o[f'fail{m}'] = round(100*np.mean([q[1] in ('max loss', 'daily loss') and q[2] <= m for q in x]))
    w = [q[2] for q in r if q[1] == 'pass']; o['med_days'] = int(np.median(w)) if w else None; o['starts'] = len(r); return o
if __name__ == '__main__':
    J = [(n, k, '2024-08-01') for n in P for k in (.005, .01, .02)] + [(n, k, '2018-06-01') for n in P if 'stock' not in P[n] for k in (.005, .01, .02)]
    with ProcessPoolExecutor(8) as ex: d = pd.DataFrame(ex.map(job, J))
    d.to_csv('reports/ftmo_odds.csv', index=False); print(d.drop(columns='trades').to_string(index=False))
