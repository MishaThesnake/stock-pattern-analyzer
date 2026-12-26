"""Night study parts C and D, terms in PROTOCOL_night.md."""
import sys, contextlib, io; sys.path.insert(0, '.'); part = sys.argv[1]
if part == 'C':
    s = open('research/stress/night.py', encoding='utf-8').read(); a, b = s.split("T = pd.concat")[0], s[s.index('def judge'):s.index("t = T[(T.year >= 2009)")]
    a = a.replace("W = lib.panel('stock')", "W = lib.panel('mid') if LIST == 'mid' else ranks(200, 500)")
    LIST = sys.argv[2]; exec(a); rng = np.random.default_rng(26); exec(b); T = pd.concat([go(n) for n in R3], ignore_index=True); print(LIST, {n: (len(g), round(g.R.mean(), 3)) for n, g in T.groupby('rule')})
    vx = W['volume'].reindex(index=days, columns=nm); judge(f'LOUD on {LIST}', T, (vx >= vx.rolling(50, min_periods=30).mean()).to_numpy()[T.s, T.j])
else:
    exec(open('research/stress/books.py', encoding='utf-8').read().split("if __name__ == '__main__':\n    if sys.argv")[0])
    from backtest import load; from falcon.engine import run as erun, signals as esig
    setup(); B = {k: v for k, v in load().items() if v.cls == 'metal'}; e = 1e-6; c, t = erun(B, esig(B, {'metal': ('trend',)}), pd.Timestamp('2005-01-03'), days[-1], risk=e, max_open=1); print('metals', len(t), 'trades,', round(t.R.mean(), 2), 'R,', list(B))
    eq, lo = (c.equity - 1)/e, (c.low - 1)/e; grp = pd.Series(days.searchsorted(c.index), c.index); keep = grp < len(days); lo = lo[keep].groupby(grp[keep]).min().reindex(range(len(days))); ed = eq[keep].groupby(grp[keep]).last().reindex(range(len(days))).ffill().fillna(0).to_numpy(); lo = np.where(np.isfinite(lo), lo, ed)
    X = []
    for r in t.itertuples():
        a, z = days.searchsorted(r.entry_date), min(days.searchsorted(r.exit_date), len(days) - 1)
        if a >= len(days) or a == 0: continue
        base = eq[eq.index < r.entry_date]; base = float(base.iloc[-1]) if len(base) else 0.; v = ed[a:z+1] - base; w = np.minimum(lo[a:z+1] - base, v); v = v.copy(); v[-1] = r.R; w = w.copy(); w[-1] = min(w[-1], r.R); X.append((a, z, v, w))
    print('path end minus engine R, worst:', round(max(abs((ed[z] - ed[a-1]) - v[-1]) for a, z, v, w in X), 3), '(re-entry the same day can add to this)')
    def join(M):
        A, Z, V, W, S = M; L = [(A[i], Z[i], V[S[i]:S[i+1]], W[S[i]:S[i+1]]) for i in range(len(A))] + X; L.sort(key=lambda q: q[0]); return np.array([q[0] for q in L]), np.array([q[1] for q in L]), np.concatenate([q[2] for q in L]), np.concatenate([q[3] for q in L]), np.r_[0, np.cumsum([len(q[2]) for q in L])]
    storm = np.zeros(len(days), bool)
    for lab, a, z in (('2005-15', '2005-02-01', '2015-12-31'), ('2016-26', '2016-01-01', '2026-03-11')):
        ai, zi = days.searchsorted(pd.Timestamp(a)), min(days.searchsorted(pd.Timestamp(z)), len(days) - 1); M5, M4 = (marks(account(k, a, z)[0]) for k in (5, 4))
        for n, M in (('plain 5', M5), ('stocks only 4', M4), ('mix 4+1', join(M4))):
            for b in (.75, 1.): r = many(*M, storm, ai, zi, b, False, False, False); print(f'{lab} {n:14s} risk {b}: passed {r[0]:.0f}%, failed {r[1]:.0f}%, {r[3]:.0f} months, starts {r[4]}')
