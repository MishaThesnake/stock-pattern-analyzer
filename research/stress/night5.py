"""Night study parts I and J, terms in PROTOCOL_night.md."""
import sys; sys.path.insert(0, '.'); part = sys.argv[1]; s4 = open('research/stress/night4.py', encoding='utf-8').read(); s3 = open('research/stress/night3.py', encoding='utf-8').read(); import textwrap; exec(s3.split("if part == 'D':")[0])
if part == 'J':
    exec(textwrap.dedent(s4[s4.index("    @njit"):s4.index("    SETS = ")])); a0 = days.searchsorted(pd.Timestamp('2005-02-01')); z0 = days.searchsorted(pd.Timestamp('2026-03-11')); NB = (z0 - a0)//126; B = np.array([a0 + 126*i for i in range(NB)]); P0 = np.random.default_rng(7).integers(0, NB, (4000, 4))
    T, *_ = account(5, '2005-02-01', '2026-03-11'); A, Z, V, W, S = marks(T); f, l = np.searchsorted(A, B), np.searchsorted(A, B + 126); m = T.R.mean(); print('passed/failed %, rows = risk, columns = edge 100, 75, 50, 0%')
    for b in (.4, .5, .6, .75, 1., 1.5): print(f'{b:4}%  ', '   '.join('%2.0f/%2.0f' % prob(A, Z, V - (1-k)*m, W - (1-k)*m, S, f, l, P0, B, b) for k in (1, .75, .5, 0)), flush=True)
else:
    def trades(n, hold=None):
        """every trade of one rule on its own slots, with its path"""
        old = J[n]; J[n] = (old[0], old[1], old[2], dict(old[3], hold=hold or old[3]['hold'])); T, *_ = account(999, '2005-02-01', '2026-03-11', None, only=(n,)); M = marks(T); i = np.argsort(T.a.to_numpy(), kind='stable'); J[n] = old; return T.iloc[i].reset_index(drop=True), M
    rng = np.random.default_rng(5)
    def verdict(lab, rows):
        d = pd.concat(rows); y = days[d.a].year <= 2015; mo = days[d.a].strftime('%Y%m'); by = {n: [round(g.d[days[g.a].year <= 2015].mean(), 3), round(g.d[days[g.a].year > 2015].mean(), 3)] for n, g in d.groupby('n')}; g = d.d.groupby(mo).agg(['sum', 'count']).to_numpy(); q = g[rng.integers(0, len(g), (2000, len(g)))].sum(1); up = 100*(q[:, 0]/q[:, 1] > 0).mean()
        print(f"{lab}: {'BETTER' if min(min(v) for v in by.values()) > 0 and up >= 95 else 'not better'} | change in average R by rule, 2005-15 and 2016-26: {by} | above 0 in {up:.0f}% of redraws", flush=True)
    P = {n: trades(n) for n in BEST}
    for n, (T, M) in P.items(): print(n, len(T), round(T.R.mean(), 3), 'days held', round((T.z - T.a).mean(), 1))
    lo, ha = [], []
    for n, (T, (A, Z, V, W, S)) in P.items():
        r0 = T.R.to_numpy(); r1, r2 = r0.copy(), r0.copy()
        for i in range(len(T)):
            v, w = V[S[i]:S[i+1]], W[S[i]:S[i+1]]
            if len(v) > 5 and v[4] < 0: r1[i] = v[4]
            if len(v) > 4 and v[3] > 0: hit = np.flatnonzero(w[4:-1] <= 0); r2[i] = .5*v[3] + .5*(0. if len(hit) else r0[i])
        if n != 'DIP': lo.append(T.assign(d=r1 - r0))
        ha.append(T.assign(d=r2 - r0))
    verdict('LOSER5', lo); verdict('HALF4', ha)
    T0 = P['STOCH'][0]
    for h in (40, 60):
        T, _ = trades('STOCH', h); y = days[T.a].year <= 2015; y0 = days[T0.a].year <= 2015; m1, m0 = (t.groupby(days[t.a].strftime('%Y%m')).R.agg(['sum', 'count']) for t in (T, T0)); ix = m1.index.union(m0.index); a, b = (x.reindex(ix).fillna(0).to_numpy() for x in (m1, m0)); k = rng.integers(0, len(ix), (2000, len(ix))); qa, qb = a[k].sum(1), b[k].sum(1); up = 100*(qa[:, 0]/qa[:, 1] > qb[:, 0]/qb[:, 1]).mean(); p = (T.R[y].mean() - T0.R[y0].mean(), T.R[~y].mean() - T0.R[~y0].mean())
        print(f"HOLD{h}: {'BETTER' if min(p) > 0 and up >= 95 else 'not better'} | {len(T)} trades {T.R.mean():+.3f}R | change {p[0]:+.3f} / {p[1]:+.3f} | above 0 in {up:.0f}% | days held {(T.z - T.a).mean():.0f}")
