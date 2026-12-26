"""Night study part V, terms in PROTOCOL_night.md. Argument: top, mid or low list."""
import sys; LIST = sys.argv[1]; s = open('research/stress/night.py', encoding='utf-8').read().split("T = pd.concat")[0]
exec(s if LIST == 'top' else s.replace("W = lib.panel('stock')", "W = lib.panel('mid') if LIST == 'mid' else ranks(200, 500)"))
def held(h):
    x, k0, h0 = MID['STOCH']; s, leave, A, kw = rule(F, 'STOCH', x, k0, h0); kw = dict(kw, hold=h or kw['hold'])
    t = pd.DataFrame(G['simulate'](px(F), A, signals(F, s, '2005-02-01'), None if leave is None else leave.to_numpy(bool), **kw), columns=col); t['late'] = days[t.a].year > 2015; t['m'] = days[t.a].strftime('%Y%m'); return t, kw['hold']
T0, h0 = held(None); rng = np.random.default_rng(14); print(LIST, f'normal limit {h0} days: {len(T0)} trades {T0.R.mean():+.3f}R')
for h in (40, 60):
    T, _ = held(h); p = [T.R[T.late == x].mean() - T0.R[T0.late == x].mean() for x in (False, True)]; m1, m0 = (t.groupby('m').R.agg(['sum', 'count']) for t in (T, T0)); ix = m1.index.union(m0.index); a, b = (x.reindex(ix).fillna(0).to_numpy() for x in (m1, m0)); k = rng.integers(0, len(ix), (2000, len(ix))); qa, qb = a[k].sum(1), b[k].sum(1); up = 100*(qa[:, 0]/qa[:, 1] > qb[:, 0]/qb[:, 1]).mean()
    print(f'  HOLD{h}: {len(T)} trades {T.R.mean():+.3f}R, change {p[0]:+.3f} / {p[1]:+.3f}, above 0 in {up:.0f}% | total {T.R.sum():.0f}R against {T0.R.sum():.0f}R', flush=True)
