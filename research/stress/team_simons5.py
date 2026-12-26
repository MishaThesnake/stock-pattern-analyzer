"""Is the random baseline fair? win70.py's random buys are any uptrend share, but the pullback's exit sells a share that is not in the top 15% at the next open."""
s = open('research/stress/win70_acct.py', encoding='utf-8').read(); exec(s[:s.rindex("if __name__ == '__main__':")])
rs = W.F['rs'].to_numpy(float); rng = np.random.default_rng(7); mo = lambda d: np.asarray(d.year*12 + d.month)
for n, v in (('DIP', DIPV), ('STOCH', PULV)):
    for lab, mask in (('top 50', np.ones(len(ft), bool)), ('FTMO', np.asarray(ft))):
        for bl, U_ in (('any uptrend share (theirs)', W.up), ('strong uptrend share (rs>=.85)', W.up & (rs >= .85))):
            for a, z in ((A, Z), (A, B), (B, Z)):
                lo, hi = W.days.searchsorted(pd.Timestamp(a)), W.days.searchsorted(pd.Timestamp(z)); S, J = np.nonzero(U_[lo:hi] & mask); S = S + lo; R, _, RR = W.run(n, v, S, J); ok = np.isfinite(R); R, S, RR = R[ok], S[ok], RR[ok]; t = W.table(n, v, a, z, mask)
                mt, mr = mo(pd.DatetimeIndex(t.day)), mo(W.days[S]); m0 = min(mt.min(), mr.min()); L = max(mt.max(), mr.max()) - m0 + 1; g = lambda m, r: (np.bincount(m - m0, r, L), np.bincount(m - m0, minlength=L)); p, b = g(mt, t.R.to_numpy()), g(mr, R); q = rng.integers(0, L, (5000, L)); df = p[0][q].sum(1)/p[1][q].sum(1) - b[0][q].sum(1)/b[1][q].sum(1)
                print(f'{n:6s}{lab:7s}{bl:32s}{a[:4]}-{z[:4]} ours {len(t)} {100*(t.R > 0).mean():.1f}% {t.R.mean():+.3f} | random {len(R)} {100*(R > 0).mean():.1f}% {R.mean():+.3f} target hit {100*np.isfinite(RR).mean():.0f}% | ours better in {100*(df > 0).mean():.0f}% of redraws')
