"""Night study part L, terms in PROTOCOL_night.md."""
import sys; sys.path.insert(0, '.'); s3 = open('research/stress/night3.py', encoding='utf-8').read(); sys.argv = ['x', 'none']; exec(s3.split("if part == 'D':")[0]); rng = np.random.default_rng(8); V = {'LATE': [], 'LIMIT': []}
def one_trade(n, j, t, how):
    _, lv, at, kw = J[n]; A = at[t-1, j]; o = O[t, j]
    if how == 'LIMIT':
        x = C[t-1, j] - .25*A
        if L[t, j] > x: return 0., 0
        o = min(o, x)
    if how == 'LATE': o = C[t, j]
    r = max(kw['k']*A, .005*o); stop = o - r; R = lambda x, u: (x - o - SIDE*(x + o) - NIGHT*o*(N[u] - N[t]))/r; last = t; lc = C[t, j]
    if how != 'LATE' and L[t, j] <= stop: return R(stop, t), 1
    held, out = 1, kw['hold'] <= 1 or lv is not None and bool(lv[t, j])
    for u in range(t + 1, len(N)):
        if C[u, j] != C[u, j]:
            if N[u] - N[last] > 10: return R(lc, u), 1
            continue
        if out: return R(O[u, j], u), 1
        if L[u, j] <= stop: return R(min(O[u, j], stop), u), 1
        held += 1; last, lc = u, C[u, j]; out = held >= kw['hold'] or lv is not None and bool(lv[u, j])
    return R(lc, last), 1
for n in ('DIP', 'STOCH'):
    T, *_ = account(999, '2005-02-01', '2026-03-11', None, only=(n,)); T = T.reset_index(drop=True); base = np.array([one_trade(n, int(j), int(a), 'OPEN')[0] for j, a in zip(T.j, T.a)]); print(n, len(T), 'replay matches the simulator, worst gap', round(float(np.abs(base - T.R).max()), 6))
    for h in V: X = np.array([one_trade(n, int(j), int(a), h) for j, a in zip(T.j, T.a)]); V[h].append(T.assign(n=n, d=X[:, 0] - base)); f = X[:, 1] > 0; print('  ', h, f'filled {100*f.mean():.0f}%, per signal {X[:,0].mean():+.3f}R, per fill {X[f,0].mean():+.3f}R, open entry {base.mean():+.3f}R; open entry on the unfilled {base[~f].mean() if (~f).any() else 0:+.3f}R')
    ov, ses = [], []
    for j, a, z in zip(T.j.astype(int), T.a.astype(int), T.z.astype(int)):
        for u in range(a, z + 1):
            if C[u, j] == C[u, j] and u < z: ses.append(C[u, j]/O[u, j] - 1)
            if u > a and C[u-1, j] == C[u-1, j] and O[u, j] == O[u, j]: ov.append(O[u, j]/C[u-1, j] - 1)
    print(f'   average move while held: overnight {1e4*np.mean(ov):+.1f}, in the session {1e4*np.mean(ses):+.1f} (hundredths of a percent)')
for h, rows in V.items():
    d = pd.concat(rows); by = {n: [round(float(g.d[days[g.a].year <= 2015].mean()), 3), round(float(g.d[days[g.a].year > 2015].mean()), 3)] for n, g in d.groupby('n')}; g = d.groupby(days[d.a].strftime('%Y%m')).d.agg(['sum', 'count']).to_numpy(); q = g[rng.integers(0, len(g), (2000, len(g)))].sum(1); up = 100*(q[:, 0] > 0).mean()
    print(h, 'BETTER' if min(min(v) for v in by.values()) > 0 and up >= 95 else 'not better', by, f'above 0 in {up:.0f}%')
