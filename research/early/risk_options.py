"""What each risk level does to the live setups under FTMO 2-Step rules. Shows options only; the owner picks the size.
Crypto trades only the 30 most traded coins of each past day (no hindsight) and risks half the stated level, like the scanner's backtest.
Usage: python research/early/risk_options.py  (writes reports/risk_options.csv)"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import pickle, pathlib
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from falcon.build import LIVE
from falcon.engine import Book, run, signals, stats
from falcon.ftmo import challenge
T = pd.Timestamp; END = T('2026-12-18'); PK = pathlib.Path('data/cache/risk_books.pkl'); LEVELS = (.0025, .005, .0075, .01, .015, .02)
MIX = {'All live setups': LIVE, 'Trend only (metals + crypto)': {k: v for k, v in LIVE.items() if k != 'stock'}}

def prepare():
    import pit_crypto, stocks17y
    from backtest import load
    from falcon.strategies import features
    _, w = pit_crypto.world(); m = pit_crypto.member(w, 20, 20); B = dict(stocks17y.books('ftmo')[0]); B.update({k: v for k, v in load().items() if v.cls == 'metal'}); ok = {}
    for s, d in w.items():
        b = Book(s, 'crypto', features(d, 'crypto')); days = {x for x in b.f.index[b.f.trend.astype(bool)] if x in m.index and m.at[x, s]}
        if days: B[s] = b; ok[s] = days
    pickle.dump((B, ok), open(PK, 'wb')); print(len(ok), 'coins with a signal while in the top 30', flush=True)

D = None
def job(a):
    global D
    D = D or pickle.load(open(PK, 'rb')); B, ok = D; name, risk, first, mult = a; b = {k: v for k, v in B.items() if v.cls in MIX[name]}; first = T(first)
    sig = {d: [x for x in v if b[x[1]].cls != 'crypto' or d in ok[x[1]]] for d, v in signals(b, MIX[name]).items()}; dates = sorted(set().union(*[x.idx for x in b.values()]))
    c, t = run(b, sig, first, END, risk=risk, mult=mult); s = stats(c, t); day = (c.low/c.equity.shift().fillna(1) - 1).min(); o = dict(setup=name, since=first.year, risk=f'{risk:.2%}', cost=mult, **s, worst_day=round(100*day, 1))
    if mult > 1: return o
    r = [(d, *challenge(b, sig, dates, d, min(365, (END - d).days), risk=risk)) for d in pd.date_range(first, END - pd.Timedelta(days=60), freq='14D')]
    for m in (60, 120, 365):
        x = [q for q in r if (END - q[0]).days >= m]; o[f'pass{m}'] = round(100*np.mean([q[1] == 'pass' and q[2] <= m for q in x])); o[f'fail{m}'] = round(100*np.mean([q[1] in ('max loss', 'daily loss') and q[2] <= m for q in x]))
    o['daily_fail365'] = round(100*np.mean([q[1] == 'daily loss' for q in r if (END - q[0]).days >= 365])); o['starts'] = len(r); return o

if __name__ == '__main__':
    prepare(); J = [(n, k, a, 1) for n in MIX for a in ('2018-01-01', '2011-01-03') for k in LEVELS] + [(n, .01, '2018-01-01', 2) for n in MIX]
    with ProcessPoolExecutor(4) as ex: d = pd.DataFrame(ex.map(job, J))
    d.to_csv('reports/risk_options.csv', index=False); pd.set_option('display.width', 260, 'display.max_columns', 40); print(d.to_string(index=False))
