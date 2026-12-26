"""Leader's check of the team: fair random baseline for the pullback, and the best three mix (d) per period."""
s = open('research/stress/win70_acct.py', encoding='utf-8').read(); exec(s[:s.index("\nif __name__ == '__main__':")])
rng = np.random.default_rng(11); strong = W.up & (W.F['rs'] >= .85).to_numpy(bool); mo = lambda d: np.asarray(d.year*12 + d.month)
def versus(n, v, pool, a, z, mask=None):
    t = W.table(n, v, a, z, mask); lo, hi = W.days.searchsorted(pd.Timestamp(a)), W.days.searchsorted(pd.Timestamp(z)); S, J = np.nonzero(pool[lo:hi] & (True if mask is None else mask)); S = S + lo; R, _, _ = W.run(n, v, S, J); ok = np.isfinite(R); R, S = R[ok], S[ok]
    mt, mr = mo(pd.DatetimeIndex(t.day)), mo(W.days[S]); U0, K = mr.min(), max(mr.max(), mt.max()) - min(mr.min(), mt.min()) + 1; U0 = min(U0, mt.min()); g = lambda m, r: (np.bincount(m - U0, r, K), np.bincount(m - U0, minlength=K)); x, y = g(mt, t.R.to_numpy()), g(mr, R)
    q = rng.integers(0, K, (5000, K)); d = x[0][q].sum(1)/x[1][q].sum(1) - y[0][q].sum(1)/y[1][q].sum(1); print(f'{n} {a[:4]}-{z[:4]} {"FTMO" if mask is not None else "top 50"}: ours {100*(t.R > 0).mean():.1f}% {t.R.mean():+.3f}R | random {100*(R > 0).mean():.1f}% {R.mean():+.3f}R | better in {100*(d > 0).mean():.0f}%')
for m in (None, ft):
    for a, z in ((A, Z), (B, Z)): versus('STOCH', PULV, strong, a, z, m); versus('DIP', DIPV, W.up, a, z, m)
RS = ('RSI2', (.5, .5, 3., False))
for lab, rules in (('d: RSI2 own + both 70', [('RSI2', None), ('DIP', DIPV), ('STOCH', PULV)]), ('RSI2 runner + both 70', [RS, ('DIP', DIPV), ('STOCH', PULV)]), ('best three own exits', [('RSI2', None), ('DIP', None), ('STOCH', None)])):
    for a, z in ((A, B), (B, Z)):
        t = account(rules, a, z); wk = (pd.Timestamp(z) - pd.Timestamp(a)).days/7; print(f'{lab:24s}{a[:4]}-{z[:4]} {len(t)} trades, {len(t)/wk:.2f} a week, {100*(t.R > 0).mean():.1f}% wins, {t.R.mean():+.3f}R')
