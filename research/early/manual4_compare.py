"""Head-to-head answers with 90% ranges, and gold longs against random gold longs. Usage: python research/early/manual4_compare.py -> reports/manual4_compare.csv, manual4_gold.csv"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from falcon import fx
from manual4 import costs, KEY
from manual4_core import load

PAIRS = [('Trend pullback', 'rejection candle', 'BASELINE breakout'), ('Trend pullback', 'structure break', 'BASELINE breakout'), ('Trend pullback', 'retest of break', 'BASELINE breakout'),
         ('Breakout and retest', 'close beyond', 'intrabar break'), ('Breakout and retest', 'strong close', 'close beyond'), ('Breakout and retest', 'retest', 'close beyond'), ('Breakout and retest', 'retest + candle', 'retest'),
         ('Mean reversion', 'back inside', 'at extension'), ('Mean reversion', 'rejection candle', 'at extension'), ('Mean reversion', 'structure break', 'at extension'),
         ('Momentum pullback', 'structure break', 'BASELINE impulse entry'), ('Momentum pullback', 'retest of break', 'BASELINE impulse entry'), ('Momentum pullback', 'directional candle', 'BASELINE impulse entry'), ('Momentum pullback', 'small consolidation break', 'BASELINE impulse entry')]

def diff(a, b, n=4000):
    """Average R of a minus b; whole months are resampled together for both."""
    g = lambda t: t.groupby(t.entry_date.dt.to_period('M')).R.agg(['sum', 'count']); j = g(a).join(g(b), how='outer', rsuffix='2').fillna(0).to_numpy(); x = j[np.random.default_rng(0).integers(0, len(j), (n, len(j)))].sum(axis=1); z = x[:, 0]/x[:, 1] - x[:, 2]/x[:, 3]
    return a.R.mean() - b.R.mean(), *np.percentile(z, [5, 95])

def gold(a):
    """Every gold long configuration: its average R, and 5 sets of random long entries with the same count, stop size and exit."""
    st, tf, lo, hi = a; h = fx.hourly('XAUUSD'); f = fx.Frame(h, tf, False); cost = costs('XAUUSD', False, float(h.close.iloc[-1])); I = f.d.index; pool = np.flatnonzero((I >= lo) & (I < hi) & np.isfinite(f.A) & (np.arange(len(I)) >= 260)); real, rnd = [], []
    for k, q in fx.RULES[st](f).items():
        m = (I[q['t']] >= lo) & (I[q['t']] < hi) & (q['t'] >= 260); t = q['t'][m]
        if len(t) < 10: continue
        px = f.c[t] if q['price'] is None else q['price'][m]; d = (px - q['stop'][m])/f.A[t]; ok = (d >= .5) & (d <= 8); d = d[ok]
        Q = q | {c: q[c][m] for c in ('t', 'price', 'stop', 'tgt') if q[c] is not None}
        for how in fx.EXITS[st]:
            if 'mean' in how or how == 'level' or not len(d): continue
            x = [v[2] for v in fx.trades(f, Q, how, cost)]; real += x
            for s in range(5):
                r = np.random.default_rng(s); b = np.sort(r.choice(pool, min(len(x), len(pool)), replace=False)); o = dict(t=b, kind='open', price=None, life=1, stop=f.c[b] - d[r.integers(0, len(d), len(b))]*f.A[b], tgt=None, dyn=None); rnd += [v[2] for v in fx.trades(f, o, how, cost)]
    return dict(strategy=st, tf=tf, period=f'{lo[:4]}-{int(hi[:4])-1}', trades=len(real), avgR=np.mean(real), random_avgR=np.mean(rnd))

if __name__ == '__main__':
    d = load(); out = []
    for st, a, b in PAIRS:
        x = d[d.strategy == st]
        for p, y in [('2005-2026', x), *x.groupby('period')]: m, lo, hi = diff(y[y.entry_type == a], y[y.entry_type == b]); out.append(dict(strategy=st, entry=a, versus=b, period=p, better_by=m, lo90=lo, hi90=hi))
    C = pd.DataFrame(out).round(3); C.to_csv('reports/manual4_compare.csv', index=False); print(C.to_string(index=False))
    J = [(st, tf, *p) for st in fx.RULES for tf in fx.TFS[st] for p in (('2006-01-01', '2017-01-01'), ('2017-01-01', '2027-01-01'))]
    with ProcessPoolExecutor(6) as ex: G = pd.DataFrame(ex.map(gold, J)).round(3)
    G.to_csv('reports/manual4_gold.csv', index=False); print(G.to_string(index=False)); h = fx.hourly('XAUUSD').close; print('gold', h.iloc[0], h[:'2016'].iloc[-1], h.iloc[-1])
