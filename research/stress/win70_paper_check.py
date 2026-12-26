"""paper_win70.py against the backtest's own trade simulator (win70.py), 2005 to Mar 2026, FTMO's shares."""
s = open('research/stress/win70_acct.py', encoding='utf-8').read(); exec(s[:s.index("\nif __name__ == '__main__':")])
import paper_win70 as p
V = dict(RSI2=None, DIP=DIPV, STOCH=PULV); P0 = lib.panel('stock'); F, J = p.rules(P0)
for n in V: a = W.J[n][0]; b = J[n][0].to_numpy(float); print(n, 'same signals', bool(np.array_equal(np.isfinite(a), np.isfinite(b))), int(np.isfinite(a).sum()))
got = pd.DataFrame(p.replay(P0, pd.Timestamp(A), paper_r2.listed())); g = got[got.status == 'closed']; ix = {str(d.date()): i for i, d in enumerate(W.days)}; cx = {c: i for i, c in enumerate(W.nm)}; bad = 0
for n in V: q = g[g.fam == n]; R, _, _ = W.run(n, V[n], np.array([ix[x] for x in q.signal]), np.array([cx[x] for x in q.sym])); bad += int((np.abs(R - q.R.to_numpy()) > 1e-9).sum()); print(n, len(q), 'trades, largest difference', np.nanmax(np.abs(R - q.R.to_numpy())))
for a, z in ((A, B), (B, Z)): t = g[(g.signal >= a) & (g.signal < z)]; wk = (pd.Timestamp(z) - pd.Timestamp(a)).days/7; print(a[:4], len(t), f'{len(t)/wk:.2f} a week, {100*(t.R > 0).mean():.1f}% wins, {t.R.mean():+.3f}R')
ev = pd.concat([pd.Series(1, pd.to_datetime(got.entry_at.dropna())), pd.Series(-1, pd.to_datetime(got.exit_at.dropna()) + pd.Timedelta(hours=1))]).sort_index().cumsum(); print('most open at once', int(ev.max()), '| differing trades', bad)
g = g[g.signal < Z]; m = pd.PeriodIndex(pd.to_datetime(g.signal), freq='M').asi8; m = m - m.min(); a, b = np.bincount(m, g.R), np.bincount(m); q = np.random.default_rng(5).integers(0, len(a), (5000, len(a))); r = a[q].sum(1)/b[q].sum(1); print('all years', len(g), f'{100*(g.R > 0).mean():.0f}% {g.R.mean():+.3f}R, 90% range', np.percentile(r, [5, 95]).round(3))
