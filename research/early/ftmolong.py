"""FTMO odds since 2011 with the long stock history. Usage: python research/early/ftmolong.py (after stocks17y.py). Writes reports/ftmo_odds_long.csv"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import stocks17y
from backtest import load
from falcon.engine import run, signals, stats
from falcon.ftmo import challenge
T = pd.Timestamp; END = T('2026-12-18'); DIPS = ('kote', 'rsi2dip'); TR = {'metal': ('trend',), 'crypto': ('trend',)}
P = {'Stock dips': {'stock': DIPS}, 'Trend metals+crypto': TR, 'Trend metals+crypto + stock dips': {**TR, 'stock': DIPS}}
B = None
def mix():
    b, _ = stocks17y.books('ftmo'); return {**b, **{k: v for k, v in load().items() if v.cls in ('metal', 'crypto')}}
def job(a):
    global B
    B = B or mix(); name, risk, first, last, cost = a; b = {k: v for k, v in B.items() if v.cls in P[name]}; sig = signals(b, P[name]); first, last = T(first), T(last)
    dates = sorted(set().union(*[x.idx for x in b.values()])); c, t = run(b, sig, first, last, risk=risk, mult=cost); s = stats(c, t)
    y = c.equity.groupby(c.index.year).last(); s['years'] = ' '.join(f'{i}:{100*v:+.0f}' for i, v in (y/y.shift().fillna(1) - 1).items())
    o = dict(setup=name, period=f'{first.year}-{last.year}', risk=f'{risk:.1%}', cost=cost, **s)
    if cost > 1: return o
    r = [(d, *challenge(b, sig, dates, d, min(365, (last - d).days), risk=risk)) for d in pd.date_range(first, last - pd.Timedelta(days=30), freq='14D')]
    for m in (30, 60, 120, 365):
        x = [q for q in r if (last - q[0]).days >= m]; o[f'p{m}'] = round(100*np.mean([q[1] == 'pass' and q[2] <= m for q in x]))
        o[f'fail{m}'] = round(100*np.mean([q[1] in ('max loss', 'daily loss') and q[2] <= m for q in x]))
    w = [q[2] for q in r if q[1] == 'pass']; o['med_days'] = int(np.median(w)) if w else None; o['starts'] = len(r); return o
if __name__ == '__main__':
    J = [(n, k, '2011-01-03', '2026-12-18', 1) for n in P for k in (.005, .01, .02)] + [(n, .01, '2011-01-03', '2026-12-18', 2) for n in P]
    J += [(n, .01, a, e, 1) for n in P for a, e in (('2011-01-03', '2017-12-31'), ('2018-01-01', '2026-12-18'))]
    with ProcessPoolExecutor(4) as ex: d = pd.DataFrame(ex.map(job, J))
    d.to_csv('reports/ftmo_odds_long.csv', index=False); pd.set_option('display.width', 250)
    print(d.drop(columns='years').to_string(index=False)); [print(r.setup, r.risk, r.period, 'cost', r.cost, '|', r.years) for r in d.itertuples() if r.risk == '1.0%']
