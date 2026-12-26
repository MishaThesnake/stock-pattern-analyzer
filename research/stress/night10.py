"""Night study parts O and P, terms in PROTOCOL_night.md. Reuses night9's account and odds."""
import sys; s9 = open('research/stress/night9.py', encoding='utf-8').read(); sys.argv = ['x', 'O']; exec(s9[:s9.index("def alike(")].replace('HOOK(t, j, held, new)', 'HOOK(n, t)'))
U = {n: base_account(999, '2005-02-01', '2026-03-11', None, only=(n,))[0].sort_values('z') for n in ('RSI2', 'DIP', 'STOCH')}
def before(T, k): z, c = T.z.to_numpy(), np.r_[0, T.R.cumsum()]; return lambda t: (lambda i: i >= k and c[i] - c[i-k] < 0)(int(np.searchsorted(z, t)))
one = {n: before(T, 20) for n, T in U.items()}; allT = pd.concat([T.assign(n=n) for n, T in U.items()]).sort_values('z'); every = before(allT, 30); D = {}
for n_, h in (('plain', lambda n, t: False), ('PAUSE1', lambda n, t: one[n](t)), ('PAUSEALL', lambda n, t: every(t))):
    HOOK = h; T, *_ = full(); g = odds_(T); p = g(P0); D[n_] = np.array([g(x) for x in OUT]); print(f'{n_:8s} {len(T)} trades {T.R.mean():+.3f}R | passed {p[0]:.0f}%, failed {p[1]:.0f}% | fails less in {100*(D[n_][:,1] < D["plain"][:,1]).mean():.0f}%, passes more in {100*(D[n_][:,0] > D["plain"][:,0]).mean():.0f}% of redraws', flush=True)
print('\nFADING'); rng = np.random.default_rng(4)
def slope(x, y): x = x - x.mean(); return float((x*y).sum()/(x*x).sum()*10)
for n, T in {**U, 'ALL': allT}.items():
    d = days[T.a]; yr = (d.year + d.dayofyear/366).to_numpy(float); R = T.R.to_numpy(float); m = d.strftime('%Y%m').to_numpy(); G = [np.flatnonzero(m == k) for k in np.unique(m)]
    s = [slope(yr[i], R[i]) for i in (np.concatenate([G[q] for q in rng.integers(0, len(G), len(G))]) for _ in range(1000))]
    print(n, {f'{a}-{min(a+4, 2026)}': (round(float(R[(d.year >= a) & (d.year < a+5)].mean()), 3), int(((d.year >= a) & (d.year < a+5)).sum())) for a in range(2005, 2026, 5)}, f'slope per ten years {slope(yr, R):+.3f}R ({np.percentile(s, 10):+.3f} to {np.percentile(s, 90):+.3f})')
for n, T in U.items(): b = np.array([one[n](t) for t in T.a]); R = T.R.to_numpy(); print(n, f'after a losing 20: {R[b].mean():+.3f}R ({b.sum()}), otherwise {R[~b].mean():+.3f}R ({(~b).sum()})')
