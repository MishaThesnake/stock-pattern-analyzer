"""The owner's idea: short a stock at its all-time high. Four versions fixed before the run, four exits, 2007-2026, costs included, against random shorts of any share in the same calendar years (same share and year would only pick shares that were rising).
Entry at the next open. One trade per share at a time; a new one starts at the earliest on the day AFTER the old one ended. If stop and target fall in one bar, the stop counts. All-time high = highest since 2004 with 3 years of history. -> reports/validation/ath_short.csv"""
import sys; sys.path[:0] = ['.', 'research/round2']
import numpy as np, pandas as pd, lib
from numba import njit
SIDE, NIGHT, N = .0007, .00022, 20          # a side, a night

@njit(cache=True)
def sim(O, H, L, C, day, sig, sp, tp, hold):
    out = []; n = len(C); free = 0
    for t in sig:
        j = t + 1
        if j >= n or j < free or not O[j] > 0 or not sp[t] > 0: continue
        e = O[j]; s = e*(1 + sp[t]); g = e*(1 - tp[t]); q = np.nan; k = j
        while k < n and k - j < hold:
            if H[k] >= s: q = s if k == j else max(s, O[k]); break
            if L[k] <= g: q = g if k == j else min(g, O[k]); break
            k += 1
        if q != q:
            if k >= n: break
            q = O[k]          # time is up: cover at the open
        out.append((t, k, ((e - q)/e - SIDE*(1 + q/e) - NIGHT*(day[k] - day[j]))/sp[t])); free = k + 1
    return out

if __name__ == '__main__':
    W = lib.panel('stock'); rng = np.random.default_rng(3); X = {}; rows = []; fw = []
    for s in W['close']:
        d = pd.DataFrame({k: W[k][s] for k in ('open', 'high', 'low', 'close', 'volume')}).dropna(subset=['open', 'high', 'low', 'close'])
        if len(d) < 900: continue
        p = d.close.shift(); a = (pd.concat([d.high - d.low, (d.high - p).abs(), (d.low - p).abs()], axis=1).max(axis=1).rolling(20).mean()/d.close).to_numpy(); top = d.high.cummax(); ok = np.arange(len(d)) >= 756; old = top.shift()
        pos = ((d.close - d.low)/(d.high - d.low).replace(0, np.nan)).fillna(.5); near = (d.close >= .995*top) & ok; first = near & ~near.shift().rolling(N).max().fillna(0).astype(bool); fresh = first & (top.shift() == top.shift(126)); rej = (d.high >= old) & (pos <= .3) & (d.volume >= 1.5*d.volume.rolling(50).mean().shift()) & ok; far = near & (d.close >= 1.06*d.close.rolling(50).mean())
        X[s] = d, a, dict(first=first.to_numpy(), fresh=fresh.to_numpy(), rejection=rej.to_numpy(), stretched=far.to_numpy()), ok & np.isfinite(a)
        for n in (5, 10, 20): f = d.close.shift(-n)/d.close - 1; fw += [(n, 'high', f[first].dropna().to_numpy()), (n, 'any', f[ok].dropna().to_numpy())]
    for n in (5, 10, 20): h, y = (np.concatenate([v for m, k, v in fw if m == n and k == w]) for w in ('high', 'any')); print(f'{n} days after an all-time high: lower {100*(h < 0).mean():.0f}% of the time, average {100*h.mean():+.2f}% | any day: {100*(y < 0).mean():.0f}%, {100*y.mean():+.2f}%')
    keys = list(X); PY = np.concatenate([X[k][0].index.year.to_numpy()[X[k][3]] for k in keys]); PS = np.concatenate([np.full(X[k][3].sum(), i) for i, k in enumerate(keys)]); PT = np.concatenate([np.flatnonzero(X[k][3]) for k in keys]); pool = {y: np.flatnonzero(PY == y) for y in np.unique(PY)}
    for nm, how in (('Fixed trade: 2.9% stop, 7.4% target', (.0287, .0742, 20, 0)), ('1.5 ATR stop, 3 ATR target', (1.5, 3., 20, 1)), ('3 ATR stop, 3 ATR target', (3., 3., 20, 1)), ('3 ATR stop, out after 5 days', (3., 99., 5, 1))):
        for v in ('first', 'fresh', 'rejection', 'stretched'):
            R = []; T = []; bm = np.zeros(20); G = {}
            for s, (d, a, S, ok) in X.items():
                A = [d[k].to_numpy(float) for k in ('open', 'high', 'low', 'close')]; day = d.index.values.astype('datetime64[D]').astype(np.int64); u = a if how[3] else np.ones(len(a)); sp, tp = how[0]*u, np.minimum(how[1]*u, .99); G[s] = lambda m, A=A, day=day, sp=sp, tp=tp: sim(*A, day, m.astype(np.int64), sp, tp, how[2]); z = G[s](np.flatnonzero(S[v] & ok))
                if z: z = np.array(z); R.append(z[:, 2]); T.append(d.index[z[:, 0].astype(int)].values)
            cy = pd.Series(pd.to_datetime(np.concatenate(T)).year).value_counts()
            for b in range(20):
                i = np.concatenate([rng.choice(pool[y], c, replace=False) for y, c in cy.items()]); o = np.lexsort((PT[i], PS[i])); i = i[o]; q = []
                for k in np.unique(PS[i]): q += [x[2] for x in G[keys[k]](PT[i][PS[i] == k])]
                bm[b] = np.mean(q)
            R = np.concatenate(R); d_ = pd.to_datetime(np.concatenate(T)); w = pd.DataFrame(dict(r=R, w=d_.to_period('W').astype(str))).groupby('w').r.agg(['sum', 'count']).to_numpy(); i = rng.integers(0, len(w), (1000, len(w))); bt = w[i, 0].sum(1)/w[i, 1].sum(1); by = pd.Series(R).groupby(d_.year).mean()
            rows.append(dict(exit=nm, version=v, trades=len(R), win=100*(R > 0).mean(), R=R.mean(), lo90=np.percentile(bt, 5), hi90=np.percentile(bt, 95), random=bm.mean(), random_better=100*(bm >= R.mean()).mean(), years_up=f'{(by > 0).sum()}/{len(by)}'))
    D = pd.DataFrame(rows); D.round(4).to_csv('reports/validation/ath_short.csv', index=False); pd.set_option('display.width', 220); print(len(X), 'shares'); print(D.round(3).to_string(index=False))
