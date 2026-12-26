"""Does an earlier high just above the entry hurt? Splits each paper-test/watch strategy's past trades by the distance, in R, from the entry to the highest high of the 250 days before the signal (leaving out the last 5 days, so a breakout's own high does not count). -> reports/validation/resistance.csv"""
import sys, pickle, pathlib, numpy as np, pandas as pd
sys.path[:0] = ['research/round2', 'research/validation']
import lib
OUT = pathlib.Path('data/cache/val'); H = lib.panel('stock')['high']
STRATS = dict(A1='AB_A1_stock', T1='RS_T1', T2='RS_T2', T3='RS_T3', T4='RS_T4', T5='RS_T5')
ix = {d: i for i, d in enumerate(H.index)}; HH = H.shift(5).rolling(245, min_periods=200).max()          # high of days -250..-6 before the signal day
rows, allt = [], []
for name, f in STRATS.items():
    t = pickle.load(open(OUT/f'{f}.pkl', 'rb'))['base']; t = t[t.d == 1].copy()
    sig = [H.index[ix[pd.Timestamp(e)] - 1] if pd.Timestamp(e) in ix else pd.NaT for e in t.entry_date]
    t['hi'] = [HH.at[s, y] if s is not pd.NaT and y in HH else np.nan for s, y in zip(sig, t.sym)]; t['gap'] = (t.hi - t.e)/t.r; t = t.dropna(subset=['gap'])
    t['zone'] = pd.cut(t.gap, [-np.inf, 0, .5, 1, np.inf], labels=['at/above old high', 'high 0-0.5R above', 'high 0.5-1R above', 'high >1R above'])
    t['name'] = name; allt.append(t)
    for z, g in t.groupby('zone', observed=False):
        bs = [g.R.sample(len(g), replace=True, random_state=k).mean() for k in range(500)] if len(g) > 5 else [np.nan]
        rows.append(dict(strategy=name, zone=z, trades=len(g), win=round(100*(g.R > 0).mean(), 1), avgR=round(g.R.mean(), 3), lo=round(np.percentile(bs, 5), 3), hi=round(np.percentile(bs, 95), 3)))
D = pd.DataFrame(rows); D.to_csv('reports/validation/resistance.csv', index=False); print(D.to_string())
A = pd.concat(allt); near = A.zone == 'high 0-0.5R above'
for n, g in A.groupby('name'):
    a, b = g.R[g.zone == 'high 0-0.5R above'], g.R[g.zone != 'high 0-0.5R above']; d = [a.sample(len(a), replace=True, random_state=k).mean() - b.sample(len(b), replace=True, random_state=k).mean() for k in range(1000)]
    print(n, 'near minus rest', round(a.mean() - b.mean(), 3), '90%', np.round(np.percentile(d, [5, 95]), 3), 'p(near better)', round(np.mean(np.array(d) > 0), 2))
