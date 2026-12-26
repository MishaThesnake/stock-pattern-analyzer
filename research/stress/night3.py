"""Night study parts D (repaired), E and F, terms in PROTOCOL_night.md."""
import sys; sys.path.insert(0, '.'); part = sys.argv[1]; exec(open('research/stress/books.py', encoding='utf-8').read().split("if __name__ == '__main__':\n    if sys.argv")[0]); setup(); storm = np.zeros(len(days), bool)
PERS = (('2005-15', '2005-02-01', '2015-12-31'), ('2016-26', '2016-01-01', '2026-03-11'))
def show(lab, per, M, b=.75, note=''): _, a, z = per; ai, zi = days.searchsorted(pd.Timestamp(a)), min(days.searchsorted(pd.Timestamp(z)), len(days) - 1); r = many(*M, storm, ai, zi, b, False, False, False); print(f'{per[0]} {lab:16s} {b}: passed {r[0]:.0f}%, failed {r[1]:.0f}%, unfinished {100-r[0]-r[1]:.0f}%, {r[3]:.0f} months {note}', flush=True)
if part == 'D':
    from backtest import load; from falcon.engine import run as erun, signals as esig
    B = {k: v for k, v in load().items() if v.cls == 'metal'}; e = 1e-6; sig = esig(B, {'metal': ('trend',)}); _, t = erun(B, sig, pd.Timestamp('2005-01-03'), days[-1], risk=e, max_open=1); X, gap = [], []
    for r in t.itertuples():
        b = B[r.sym]; i = b.idx[r.entry_date]; sd = max(d for d, v in sig.items() if d < r.entry_date and any(x[1] == r.sym for x in v)); one_ = {sd: [x for x in sig[sd] if x[1] == r.sym]}
        c, u = erun({r.sym: b}, one_, sd, r.exit_date, risk=e, max_open=1); u = u.iloc[0]; gap.append(abs(u.R - r.R)); c = c[c.index >= r.entry_date]; eq, lo = (c.equity - 1)/e, (c.low - 1)/e; a, z = days.searchsorted(r.entry_date), min(days.searchsorted(r.exit_date), len(days) - 1)
        if a >= len(days) - 1: continue
        g = np.clip(days.searchsorted(c.index), a, z); v = eq.groupby(g).last().reindex(range(a, z+1)).ffill().bfill().to_numpy(); w = np.minimum(lo.groupby(g).min().reindex(range(a, z+1)).to_numpy(), v); w = np.where(np.isfinite(w), w, v); X.append((a, z, v, w))
    print('metals', len(X), 'trades', round(t.R.mean(), 3), 'R; replayed alone vs engine, worst gap', round(max(gap), 4), 'R; path end vs R', round(max(abs(x[2][-1] - q) for x, q in zip(X, t.R)), 4))
    def join(M):
        A, Z, V, W, S = M; Q = sorted([(A[i], Z[i], V[S[i]:S[i+1]], W[S[i]:S[i+1]]) for i in range(len(A))] + X, key=lambda q: q[0]); return np.array([q[0] for q in Q]), np.array([q[1] for q in Q]), np.concatenate([q[2] for q in Q]), np.concatenate([q[3] for q in Q]), np.r_[0, np.cumsum([len(q[2]) for q in Q])]
    for p in PERS:
        M5, M4 = (marks(account(k, p[1], p[2])[0]) for k in (5, 4))
        for b in (.75, 1.): show('plain 5', p, M5, b); show('mix 4+1', p, join(M4), b)
elif part == 'E':
    import paper_r2, run as r2run; sys.modules.setdefault('lib', lib) if 'lib' in globals() else None; import lib as L2; b = L2.Bench('stock') if 'kind' in L2.Bench.__init__.__code__.co_varnames else L2.Bench('stock')
    for f in ('F3', 'F4', 'F8'):
        G2 = dict(b.F); G2['mok'] = G2['mok'].astype(bool); sc, kw = r2run.rule(G2, f, paper_r2.CFG[f]); c = b.F['close']; ma = kw.get('ma'); lv = None if not ma else (c < b.F[ma]).reindex(index=days, columns=nm).fillna(False).to_numpy(bool)
        J[f] = (sc.reindex(index=days, columns=nm).to_numpy(float), lv, b.F['atr'].reindex(index=days, columns=nm).to_numpy(float), dict(k=kw['k'], hold=kw.get('hold') or 10**6, per=kw.get('per', 3), slots=kw.get('slots', 8), lim=None)); print(f, kw)
    for n, s in (('BEST3', BEST), ('BEST3 no STOCH', ('RSI2', 'DIP')), ('ALERTS', ('RSI2', 'DIP', 'F3', 'F4', 'F8')), ('ALL SIX', ('RSI2', 'DIP', 'STOCH', 'F3', 'F4', 'F8'))):
        for p in PERS: T, *_ = account(5, p[1], p[2], None, only=s); show(n, p, marks(T), .75, f'| {len(T)} trades, {T.R.mean():+.3f}R')
else:
    for p in PERS:
        T, *_ = account(5, p[1], p[2]); A, Z, V, W, S = marks(T); m = T.R.mean()
        for k in (1, .75, .5, .25, 0): h = (1 - k)*m; show(f'edge {k:.0%}', p, (A, Z, V - h, W - h, S), .75, f'| {m - h:+.3f}R')
