"""Night study parts G and H, terms in PROTOCOL_night.md."""
import sys; sys.path.insert(0, '.'); part = sys.argv[1]
if part == 'H':
    s = open('research/stress/night.py', encoding='utf-8').read(); exec(s.split("E = pd.read_parquet")[0]); rng = np.random.default_rng(26); exec(s[s.index('def judge'):s.index("t = T[(T.year >= 2009)")]); c = F['close']; mk = W['mkt'].reindex(days)
    judge('RESIDUAL', T, c.pct_change(5, fill_method=None).lt(mk.pct_change(5), axis=0).to_numpy()[T.s, T.j])
else:
    s = open('research/stress/night3.py', encoding='utf-8').read(); sys.argv = ['x', 'none']; exec(s.split("if part == 'D':")[0]); e = s[s.index("    import paper_r2, run as r2run"):s.index("    for n, s in (('BEST3', BEST)")]; import textwrap; exec(textwrap.dedent(e))
    @njit
    def acct(A, Z, V, W, S, first, last, pick, B, risk):
        """pick: block numbers laid end to end; trades keep their own length and offset inside the block"""
        LEN = 126; live = np.empty(4000, np.int64); t0 = np.empty(4000, np.int64); n = 0
        for q in range(len(pick)):
            for g in range(first[pick[q]], last[pick[q]]): live[n] = g; t0[n] = q*LEN + (A[g] - B[pick[q]]); n += 1
        cash = 0.; prev = 0.; target = 10.; T = len(pick)*LEN; base = np.zeros(T); low = np.zeros(T)
        start = 0; step = 1
        while True:
            for t in range(start, T): base[t] = 0.; low[t] = 0.
            for i in range(n):
                if t0[i] < start: continue
                g = live[i]; m = Z[g] - A[g]
                for t in range(t0[i], T):
                    u = min(t - t0[i], m); base[t] += risk*V[S[g] + u]; low[t] += risk*(W[S[g] + u] if t - t0[i] < m else V[S[g] + m])
            prev = 0.; done = -1
            for t in range(start, T):
                if low[t] <= -10 or low[t] - prev <= -5: return 0
                if base[t] >= target: done = t; break
                prev = base[t]
            if done < 0: return -1
            if step == 2: return 1
            step = 2; start = done + 1; target = 5.
    @njit
    def prob(A, Z, V, W, S, first, last, P, B, risk):
        ok = bad = 0
        for i in range(len(P)): r = acct(A, Z, V, W, S, first, last, P[i], B, risk); ok += r == 1; bad += r == 0
        return 100*ok/len(P), 100*bad/len(P)
    SETS = {'BEST3': BEST, 'ALERTS': ('RSI2', 'DIP', 'F3', 'F4', 'F8'), 'BEST3+breakout': (*BEST, 'F3'), 'BEST3+gap up': (*BEST, 'F4'), 'BEST3+smooth': (*BEST, 'F8'), 'STOCH alone': ('STOCH',)}
    a0 = days.searchsorted(pd.Timestamp('2005-02-01')); z0 = days.searchsorted(pd.Timestamp('2026-03-11')); NB = (z0 - a0)//126; B = np.array([a0 + 126*i for i in range(NB)]); rng = np.random.default_rng(7); D = {}
    P0 = rng.integers(0, NB, (6000, 4)); OUT = [(lambda pool: pool[rng.integers(0, NB, (400, 4))])(rng.integers(0, NB, NB)) for _ in range(200)]
    for n, st in SETS.items():
        T, *_ = account(5, '2005-02-01', '2026-03-11', None, only=st); M = marks(T); A = M[0]; f, l = np.searchsorted(A, B), np.searchsorted(A, B + 126); p = prob(*M, f, l, P0, B, .75); q = np.array([prob(*M, f, l, x, B, .75) for x in OUT]); D[n] = q
        print(f'{n:15s} {len(T)} trades {T.R.mean():+.3f}R | passed {p[0]:.0f}% (80% range {np.percentile(q[:,0],10):.0f}-{np.percentile(q[:,0],90):.0f}), failed {p[1]:.0f}% ({np.percentile(q[:,1],10):.0f}-{np.percentile(q[:,1],90):.0f}) | BEST3 passes more in {100*(D["BEST3"][:,0] > q[:,0]).mean():.0f}% of redraws', flush=True)
