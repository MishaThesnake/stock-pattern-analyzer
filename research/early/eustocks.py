"""Backtest the stock setups on 11 European FTMO stocks. Usage: python research/early/eustocks.py  (writes reports/eustocks.csv)"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd
from falcon import data, velotrade
from falcon.engine import COST, Book, run, signals, stats
from falcon.strategies import features, rs_rank
from stocks17y import SETUPS, ci, rand_sig
T = pd.Timestamp

def books():
    eu, us = data.eu_stocks(), data.stocks_long(); cl = pd.DataFrame({t: d.close for t, d in us.items()}); out = {}
    home = pd.DataFrame({s: d.close.reindex(cl.index, method='ffill', limit=5) for s, d in eu.items()}); rs = rs_rank(cl.join(home, rsuffix='_eu'))
    for s, d in eu.items():
        r = rs[s+'_eu' if s in cl else s].reindex(d.index, method='ffill', limit=5); b = Book(s, 'stock', velotrade.add(features(d, 'stock', r)))
        b.f['anyday'] = b.f.ma200.notna(); b.f['updays'] = (b.f.close > b.f.ma50) & (b.f.ma50 > b.f.ma200) & (b.f.rs >= .8); out[s] = b
    return out

if __name__ == '__main__':
    B = books(); rows = []; big = dict(max_open=999, risk=1e-5); end = '2026-12-18'
    def go(name, st, a, e, cost=1, pool=None, seed=0, **kw):
        old = dict(COST['stock']); [COST['stock'].__setitem__(k, v*cost) for k, v in old.items()]
        sig = signals(B, {'stock': st}) if pool is None else rand_sig(B, st[0], pool, np.random.default_rng(seed))
        c, t = run(B, sig, T(a), T(e), **(kw or big)); COST['stock'].update(old); return dict(name=name, period=f'{a[:4]}-{e[:4]}', cost=cost, **(stats(c, t) if len(t) else {})), t
    for s in SETUPS:
        for a, e, k in [('2002-01-01', '2010-12-31', 1), ('2011-01-03', '2018-12-31', 1), ('2019-01-01', end, 1), ('2011-01-03', end, 1), ('2011-01-03', end, 2)]:
            if a < '2011' and s in ('trend', 'rsi2dip'): continue          # these need the US relative-strength ranking, which starts in 2011
            r, t = go(s, (s,), a, e, k)
            if len(t) > 5: r['lo'], r['hi'] = ci(t)
            rows.append(r)
    d = pd.DataFrame(rows).drop(columns=['pct_yr', 'maxdd', 'per_week']); d.to_csv('reports/eustocks.csv', index=False); print(d.to_string(index=False))
    for s, p in (('trend', 'template'), ('rsi2dip', 'updays'), ('kote', 'anyday')): print('random', s, round(np.mean([go('', (s,), '2011-01-03', end, pool=p, seed=i)[0]['avgR'] for i in range(10)]), 3))
    for st in (('kote', 'rsi2dip'), ('kote',), ('rsi2dip',)): print('ACCOUNT 1% risk', st, go('', st, '2011-01-03', end, risk=.01)[0])
