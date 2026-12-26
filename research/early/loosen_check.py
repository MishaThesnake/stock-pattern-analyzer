"""Does the looser stock rule (no 'above 50-day') hold on stocks that were not used to find it? Usage: python research/early/loosen_check.py"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd
import eustocks, rank, stocks17y
from falcon import data
from falcon.engine import run
from falcon.strategies import features, rs_rank
T = pd.Timestamp; A, MID, END = T('2011-01-03'), T('2018-12-31'), rank.END; FULL = ['above 50-day', '50 above 200-day', 'RSI-2 under 10', 'top 20% strength']; LOOSE = FULL[1:]
if __name__ == '__main__':
    allb, _, names = stocks17y.pickle.load(open(stocks17y.PK, 'rb')); raw = data.stocks_long(); rs = rs_rank(pd.DataFrame({t: d.close for t, d in raw.items()})); ftmo = set(names.values())
    R = {t: rank.rules('rsi2dip', features(raw[t], 'stock', rs[t]), 'stock') for t in allb}; eu = eustocks.books(); RE = {s: rank.rules('rsi2dip', b.f, 'stock') for s, b in eu.items()}
    G = {'FTMO US (found here)': ({t: b for t, b in allb.items() if t in ftmo}, R), 'other US (unseen)': ({t: b for t, b in allb.items() if t not in ftmo}, R), 'Europe (unseen)': (eu, RE)}; rows = []
    for g, (B, rr) in G.items():
        full = {s: rr[s][FULL].all(axis=1) for s in B}; loose = {s: rr[s][LOOSE].all(axis=1) for s in B}
        for lab, M in {'current 4 rules': full, 'without above 50-day': loose, 'only the added trades (below 50-day)': {s: loose[s] & ~full[s] for s in B}}.items():
            sig = {}
            for s, m in M.items():
                for d in m.index[m]: sig.setdefault(d, []).append((0., s, 'rsi2dip', B[s].idx[d]))
            _, t = run(B, sig, A, END, max_open=99999, risk=1e-6); _, t2 = run(B, sig, A, END, max_open=99999, risk=1e-6, mult=2); lo, hi = stocks17y.ci(t)
            rows.append(dict(group=g, rules=lab, trades=len(t), win=100*(t.R > 0).mean(), avgR=t.R.mean(), lo90=lo, hi90=hi, half1=t[t.entry_date <= MID].R.mean(), half2=t[t.entry_date > MID].R.mean(), avgR_2x=t2.R.mean(), worst_year=t.groupby(t.entry_date.dt.year).R.mean().min()))
        # same exits, random days in the same pool (50 above 200-day, top 20% strength), any RSI
        rng = np.random.default_rng(0); x = []
        for _ in range(5):
            sig = {}
            for s in B:
                p = rr[s].index[rr[s][['50 above 200-day', 'top 20% strength']].all(axis=1)]; n = min(int(loose[s].sum()), len(p))
                for d in rng.choice(p.to_numpy(), n, replace=False): sig.setdefault(T(d), []).append((0., s, 'rsi2dip', B[s].idx[T(d)]))
            x.append(run(B, sig, A, END, max_open=99999, risk=1e-6)[1].R.mean())
        rows.append(dict(group=g, rules='random days, same pool', avgR=np.mean(x)))
    d = pd.DataFrame(rows).round(3); d.to_csv('reports/loosen_check.csv', index=False); pd.set_option('display.width', 250); print(d.to_string(index=False))
