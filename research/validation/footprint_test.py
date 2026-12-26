"""Do chart footprints matter? For each past trade: nearest selling footprint above the entry and buying footprint below, in R. -> reports/validation/footprint.csv"""
import sys, pickle, pathlib, numpy as np, pandas as pd
sys.path[:0] = ['research/round2', 'research/validation', '.']
import lib
from falcon import footprint as fp
OUT = pathlib.Path('data/cache/val'); W = lib.panel('stock')
F = {}; ix = {d: i for i, d in enumerate(W['close'].index)}
def frame(s):
    if s not in F: F[s] = pd.DataFrame({k: W[k][s] for k in ('open', 'high', 'low', 'close', 'volume')})
    return F[s]
STRATS = dict(A1='AB_A1_stock', T1='RS_T1', T2='RS_T2', T3='RS_T3', T4='RS_T4', T5='RS_T5'); rows = []
for name, f in STRATS.items():
    t = pickle.load(open(OUT/f'{f}.pkl', 'rb'))['base']; t = t[t.d == 1]
    for x in t.itertuples():
        e = pd.Timestamp(x.entry_date)
        if e not in ix: continue
        n = fp.near(frame(x.sym), ix[e] - 1, x.e, x.r); rows.append(dict(name=name, R=x.R, sell_R=n['sell_R'], buy_R=n['buy_R']))
A = pd.DataFrame(rows); A['sell'] = pd.cut(A.sell_R.fillna(99), [-1, .5, 1, 98, 100], labels=['sell zone <0.5R above', '0.5-1R', '>1R', 'none above'])
A['buy'] = pd.cut(A.buy_R.fillna(99), [-1, .5, 1, 98, 100], labels=['buy zone <0.5R below', '0.5-1R', '>1R', 'none below'])
out = []
for col in ('sell', 'buy'):
    for (n, z), g in A.groupby(['name', col], observed=False):
        out.append(dict(test=col, strategy=n, zone=z, trades=len(g), win=round(100*(g.R > 0).mean(), 1) if len(g) else None, avgR=round(g.R.mean(), 3) if len(g) else None))
D = pd.DataFrame(out); D.to_csv('reports/validation/footprint.csv', index=False); print(D.to_string())
rng = np.random.default_rng(1)
for col, z in (('sell', 'sell zone <0.5R above'), ('buy', 'buy zone <0.5R below')):
    for n, g in A.groupby('name'):
        a, b = g.R[g[col] == z].to_numpy(), g.R[g[col] != z].to_numpy()
        if len(a) < 10: print(col, n, 'too few', len(a)); continue
        d = np.array([rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(1000)])
        print(col, n, f'{len(a)} trades, {a.mean():+.3f}R vs {b.mean():+.3f}R, near better in {100*(d > 0).mean():.0f}% of resamples')
