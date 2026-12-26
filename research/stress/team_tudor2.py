"""FTMO has no time limit: the same four options followed for 10 years instead of 24 months, 0.75% risk (and 0.5%, 1% at full edge)."""
s_ = open('research/stress/team_tudor.py', encoding='utf-8').read(); exec(s_[:s_.index("if __name__ == '__main__':")])
PL = np.random.default_rng(11).integers(0, NB, (800, 20))
for lab, only, var in OPT:
    T, M, _ = acct70(only, var, mask=mask); f, l = spans(M); m = T.R.mean()
    for k, e in ((.5, 1), (.75, 1), (.75, .75), (1., 1)): q = run7(*M, f, l, PL, B, k, (1 - e)*m, 5., 5.); print(f'{lab} {k}% edge {100*e:.0f}: 10 years {100*(q == 1).mean():.0f}/{100*(q == 0).mean():.0f}/{100*(q == -1).mean():.0f} | {time.time()-T00:.0f}s', flush=True)
