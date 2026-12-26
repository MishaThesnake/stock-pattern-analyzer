"""Is any rule unnecessary? Re-tests each live setup with one rule removed. Usage: python research/early/loosen.py  (writes reports/loosen.csv)"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd
import rank, stocks17y
from backtest import load
from falcon import data
from falcon.build import LIVE
from falcon.engine import run, stats
from falcon.strategies import features, rs_rank
T = pd.Timestamp
if __name__ == '__main__':
    world = load(); rows = []
    for cls, (st,) in LIVE.items():
        if cls == 'stock':
            B, _ = stocks17y.books('ftmo'); raw = data.stocks_long(); rs = rs_rank(pd.DataFrame({t: d.close for t, d in raw.items()})); R = {t: rank.rules(st, features(raw[t], 'stock', rs[t]), cls) for t in B}
        else: B = {k: b for k, b in world.items() if b.cls == cls}; R = {s: rank.rules(st, b.f, cls) for s, b in B.items()}
        names = list(next(iter(R.values())).columns); a, mid = rank.START[cls]
        only = {'trend': {'ONLY breakout + above 50-day': ['20-day breakout', 'above 50-day']}, 'rsi2dip': {'ONLY RSI-2 + above 50-day': ['RSI-2 under 10', 'above 50-day']}}[st]
        sets = {'all rules': names, **{f'without {n}': [x for x in names if x != n] for n in names}, **only}
        for lab, keep in sets.items():
            sig = {}
            for s, r in R.items():
                for d in r.index[r[keep].all(axis=1)]: sig.setdefault(d, []).append((0., s, st, B[s].idx[d]))
            _, t = run(B, sig, T(a), rank.END, max_open=99999, risk=1e-6); lo, hi = stocks17y.ci(t)
            c1, t1 = run(B, sig, T(a), rank.END); c2, t2 = run(B, sig, T(a), rank.END, mult=2); q = stats(c1, t1)
            rows.append(dict(market=cls, rules=lab, trades=len(t), per_month=len(t)/((rank.END - T(a)).days/30.4), win=100*(t.R > 0).mean(), avgR=t.R.mean(), lo90=lo, hi90=hi, half1=t[t.entry_date <= mid].R.mean(), half2=t[t.entry_date > mid].R.mean(), totalR=t.R.sum(), pct_yr=q['pct_yr'], maxdd=q['maxdd'], pct_yr_2x=stats(c2, t2)['pct_yr']))
    d = pd.DataFrame(rows).round(2); d.to_csv('reports/loosen.csv', index=False); pd.set_option('display.width', 250); print(d.to_string(index=False))
