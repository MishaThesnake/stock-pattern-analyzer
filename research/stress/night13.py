"""Night study parts T and U, terms in PROTOCOL_night.md."""
s = open('research/stress/night11.py', encoding='utf-8').read(); exec(s[:s.index("T, *_ = full()")])
LEV = 1e9; ENT = {}; k = "r = max(kw['k']*A, .005*o); new[n]"; assert src.count(k) == 1
exec(src.replace(k, "r = max(kw['k']*A, .005*o)\n                if sum(.75*q_[0]/q_[1] for q_ in held.values()) + .75*o/r > LEV: continue\n                ENT[(n, j, t)] = (o, r); new[n]") + "return pd.DataFrame(out, columns=['n', 'j', 'a', 'z', 'R']), val[a:e+1], worst[a:e+1], size[a:e+1]\n")
rng = np.random.default_rng(13); nm = F['close'].columns; E = pd.read_parquet('data/raw/earnings/earnings.parquet', columns=['ticker', 'first_tradeable_session']); E['t'] = E.ticker.str.replace('.', '-'); E['d'] = pd.to_datetime(E.first_tradeable_session); E = E[E.t.isin(nm) & E.d.notna()]
rep = {nm.get_loc(t): np.unique(days.searchsorted(g.d)) for t, g in E.groupby('t') if len(g) >= 8}; rows = []
for n in ('RSI2', 'DIP', 'STOCH'):
    for x in account(999, '2009-01-01', '2026-03-11', None, only=(n,))[0].itertuples():
        if x.j not in rep: continue
        o, r = ENT[(n, x.j, x.a)]; q = rep[x.j]; q = q[q > x.a]; e = int(q[0]) if len(q) else 10**9; new = x.R; hit = e <= x.z
        if hit: c = C[e-1, x.j]; new = (c - o - SIDE*(c + o) - NIGHT*o*(N[e-1] - N[x.a]))/r if c == c else x.R
        rows.append((n, x.a, x.R, new, hit, e <= x.a + 4))
D = pd.DataFrame(rows, columns=['n', 'a', 'R', 'new', 'hit', 'soon']); D['m'] = days[D.a].strftime('%Y%m'); D['late'] = days[D.a].year > 2015; G = [g for _, g in D.groupby('m')]
f_exit = lambda d: (d.new - d.R).mean(); f_skip = lambda d: d.R[~d.soon].mean() - d.R[d.soon].mean()
print(len(D), 'trades,', int(D.hit.sum()), 'held into a report:', round(D.R[D.hit].mean(), 3), 'R held,', round(D.new[D.hit].mean(), 3), 'R sold before | worst five held', D.R[D.hit].nsmallest(5).round(1).tolist(), 'sold before', D.new[D.hit].nsmallest(5).round(1).tolist())
for lab, fn in (('EXIT', f_exit), ('SKIP', f_skip)):
    p = [fn(D[~D.late]), fn(D[D.late])]; q = [fn(pd.concat([G[i] for i in rng.integers(0, len(G), len(G))])) for _ in range(1000)]; up = 100*(np.array(q) > 0).mean()
    print(lab, 'BETTER' if min(p) > 0 and up >= 95 else 'not better', [round(x, 3) for x in p], f'above 0 in {up:.0f}%', {n: round(fn(g), 3) for n, g in D.groupby('n')}, '| would skip' if lab == 'SKIP' else '', int(D.soon.sum()) if lab == 'SKIP' else '')
print('\nROOM')
for LEV in (1e9, 300., 100.):
    ENT.clear(); T, *_ = full(); M = marks(T); f, l = np.searchsorted(M[0], B), np.searchsorted(M[0], B + 126); m = T.R.mean(); tot = np.zeros(len(N)); one_ = [.75*ENT[(x.n, x.j, x.a)][0]/ENT[(x.n, x.j, x.a)][1] for x in T.itertuples()]
    for x, y in zip(T.itertuples(), one_): tot[x.a:x.z] += y
    tot = tot[a0:z0]; q = [run_(*M, f, l, P0, B, .75, (1 - e)*m, 5., 5., True, False)[:, 0] for e in (1, .75)]
    print(f'limit {LEV:.0f}%: {len(T)} trades {m:+.3f}R, one trade {np.median(one_):.0f}% of the account (largest {max(one_):.0f}%), total on days with trades: median {np.median(tot[tot > 0]):.0f}%, over 100% on {100*(tot > 100).mean():.0f}% of days, over 300% on {100*(tot > 300).mean():.1f}% | passed/failed', ' '.join(f'{100*(o == 1).mean():.0f}/{100*(o == 0).mean():.0f}' for o in q), flush=True)
