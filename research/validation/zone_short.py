"""The owner's selling-zone idea: short when price returns to a zone that turned it down several times. Rules fixed before the run.
Touch = a swing high (highest of 5 days either side) followed within 20 days by a fall of 2+ ATR. Only touches at least 20 days old count, so nothing uses the future.
Zone = 2+ or 3+ touches in the past 252 days, 10+ days apart, within 1 ATR of today's high, and no close more than 1 ATR above them since the first touch.
Versions: touch2, touch3, and touch2_turn / touch3_turn (that day also closes in the bottom 40% of its range). Signals 10+ days apart. Costs, simulator, exits and random shorts as in ath_short.py. -> reports/validation/zone_short.csv"""
import sys; sys.path[:0] = ['.', 'research/round2', 'research/validation']
import numpy as np, pandas as pd, lib
from ath_short import sim
VER = ('touch2', 'touch3', 'touch2_turn', 'touch3_turn')

def touches(H, L, C, atr):
    """For every day, the earlier rejections in today's zone."""
    n = len(H); P = []
    for p in range(25, n - 5):
        if H[p] >= H[p-5:p+6].max() and np.isfinite(atr[p]) and L[p+1:p+21].min() <= H[p] - 2*atr[p]: P.append(p)
    P = np.array(P, int); out = [()]*n
    for t in range(280, n):
        c = P[(P >= t - 252) & (P <= t - 20)]; c = c[np.abs(H[c] - H[t]) <= atr[t]]; k = []
        for p in c:
            if not k or p - k[-1] >= 10: k.append(p)
        if len(k) >= 2 and C[k[0]:t+1].max() <= H[k].max() + atr[t]: out[t] = tuple(k)
    return out

if __name__ == '__main__':
    W = lib.panel('stock'); rng = np.random.default_rng(3); X = {}; rows = []; fw = []
    for s in W['close']:
        d = pd.DataFrame({k: W[k][s] for k in ('open', 'high', 'low', 'close')}).dropna()
        if len(d) < 900: continue
        p = d.close.shift(); atr = pd.concat([d.high - d.low, (d.high - p).abs(), (d.low - p).abs()], axis=1).max(axis=1).rolling(20).mean().to_numpy()
        H, L, C = (d[k].to_numpy(float) for k in ('high', 'low', 'close')); T = touches(H, L, C, atr); cnt = np.array([len(x) for x in T])
        if s == 'V':
            for t in range(len(d) - 5, len(d)): print('V', d.index[t].date(), 'high', round(H[t], 2), 'close', round(C[t], 2), 'ATR', round(atr[t], 2), 'touches', [(str(d.index[q].date()), round(H[q], 2)) for q in T[t]])
            top = np.argsort(H[-253:-1])[::-1][:400]; piv = [q for q in range(len(d) - 253, len(d) - 5) if H[q] >= H[q-5:q+6].max()]
            print('V swing highs, past year:', [(str(d.index[q].date()), round(H[q], 2)) for q in piv])
        turn = (C - L) <= .4*(H - L); ok = (np.arange(len(d)) >= 756) & np.isfinite(atr); S = {}
        for v in VER:
            m = (cnt >= int(v[5])) & ok & (turn if 'turn' in v else True); last = -99; z = np.zeros(len(d), bool)
            for t in np.flatnonzero(m):
                if t - last >= 10: z[t] = True; last = t
            S[v] = z
        X[s] = d, atr/C, S, ok
        for n in (5, 10, 20):
            f = d.close.shift(-n)/d.close - 1
            fw += [(n, v, f[S[v]].dropna().to_numpy()) for v in VER] + [(n, 'any', f[ok].dropna().to_numpy())]
    for n in (5, 10, 20): print(n, 'days later:', {v: f'lower {100*(x < 0).mean():.0f}%, avg {100*x.mean():+.2f}%' for v in VER + ('any',) for x in [np.concatenate([a for m, k, a in fw if m == n and k == v])]})
    keys = list(X); PY = np.concatenate([X[k][0].index.year.to_numpy()[X[k][3]] for k in keys]); PS = np.concatenate([np.full(X[k][3].sum(), i) for i, k in enumerate(keys)]); PT = np.concatenate([np.flatnonzero(X[k][3]) for k in keys]); pool = {y: np.flatnonzero(PY == y) for y in np.unique(PY)}
    for nm, how in (('Fixed trade: 2.9% stop, 7.4% target', (.0287, .0742, 20, 0)), ('1.5 ATR stop, 3 ATR target', (1.5, 3., 20, 1)), ('3 ATR stop, 3 ATR target', (3., 3., 20, 1)), ('3 ATR stop, out after 5 days', (3., 99., 5, 1))):
        G = {}
        for s, (d, a, S, ok) in X.items():
            A = [d[k].to_numpy(float) for k in ('open', 'high', 'low', 'close')]; day = d.index.values.astype('datetime64[D]').astype(np.int64); u = a if how[3] else np.ones(len(a)); sp, tp = how[0]*u, np.minimum(how[1]*u, .99)
            G[s] = lambda m, A=A, day=day, sp=sp, tp=tp: sim(*A, day, m.astype(np.int64), sp, tp, how[2])
        for v in VER:
            R = []; T = []; bm = np.zeros(20)
            for s, (d, a, S, ok) in X.items():
                z = G[s](np.flatnonzero(S[v]))
                if z: z = np.array(z); R.append(z[:, 2]); T.append(d.index[z[:, 0].astype(int)].values)
            cy = pd.Series(pd.to_datetime(np.concatenate(T)).year).value_counts()
            for b in range(20):
                i = np.concatenate([rng.choice(pool[y], c, replace=False) for y, c in cy.items()]); i = i[np.lexsort((PT[i], PS[i]))]; q = []
                for k in np.unique(PS[i]): q += [x[2] for x in G[keys[k]](PT[i][PS[i] == k])]
                bm[b] = np.mean(q)
            R = np.concatenate(R); w = pd.DataFrame(dict(r=R, w=pd.to_datetime(np.concatenate(T)).to_period('W').astype(str))).groupby('w').r.agg(['sum', 'count']).to_numpy(); i = rng.integers(0, len(w), (1000, len(w))); bt = w[i, 0].sum(1)/w[i, 1].sum(1)
            rows.append(dict(exit=nm, version=v, trades=len(R), win=100*(R > 0).mean(), R=R.mean(), lo90=np.percentile(bt, 5), hi90=np.percentile(bt, 95), random=bm.mean(), random_better=100*(bm >= R.mean()).mean()))
    D = pd.DataFrame(rows); D.round(4).to_csv('reports/validation/zone_short.csv', index=False); pd.set_option('display.width', 220); print(len(X), 'shares', min(x[0].index[756] for x in X.values()).date(), max(x[0].index[-1] for x in X.values()).date()); print(D.round(3).to_string(index=False))
