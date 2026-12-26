"""Attack 6a: is the random twin fair? Random buys that share the market filter, the trend, or the very same days. 300 runs each."""
from common import *
from concurrent.futures import ProcessPoolExecutor
N = 300
def out(i, x, name, m): m = np.asarray(m); return dict(id=i, real=x, twin=name, twin_R=np.nanmean(m), sd=np.nanstd(m), edge=x - np.nanmean(m), p=np.nanmean(m >= x))
def team(key):
    import os; os.chdir(ROOT); import paper_r2, run as r2, run3, lib
    fam = dict(T1='F1', T2='F3', T3='F4', T4='F8', T5='G2')[key]; b = run3.bench('G2' if fam == 'G2' else 'G3'); F = dict(b.F); mok = b.F['mok'].astype(bool); F['mok'] = mok; A, Z = ('2010-07-01' if fam == 'G2' else '2005-02-01'), '2026-03-11'
    cfg = (.1, -99, 20, 1) if fam == 'G2' else paper_r2.CFG[fam]; sc, kw = (run3.rule(b.F, fam, cfg) if fam == 'G2' else r2.rule(F, fam, cfg)); kw = {k: v for k, v in kw.items() if k != 'd'}; x = b.run(sc, A, Z, **kw).R.mean(); i, j = b.span(A, Z); s = sc.to_numpy(float); n = np.isfinite(s[i:j+1]).sum(1); up = mok.to_numpy()[i:j+1]; el = b.el
    lead = (b.F['elig'] & (b.F['rs'] >= .7) & (b.F['close'] > b.F['ma50']) & (b.F['ma50'] > b.F['ma200'])).to_numpy(); rows = []
    def go(rng, kind):
        R = np.full(s.shape, np.nan); mem = lead if 'leader' in kind else el; k = n.copy()
        if kind.startswith('any'): k = rng.permutation(n)
        elif kind.startswith('up'): k = np.zeros_like(n); u = np.flatnonzero(up); v = np.zeros(len(u), int); w = n[n > 0]; w = w[:len(u)]; v[rng.choice(len(u), len(w), replace=False)] = w; k[u] = v
        for q in np.flatnonzero(k): m = np.flatnonzero(mem[i+q]); p = rng.permutation(m)[:k[q]]; R[i+q, p] = rng.random(len(p))
        return b.run(R, A, Z, **kw).R.mean()
    for name in ('any day (builder)', 'up-market days', 'up-market days, leader names', 'same days, any member', 'same days, leader names'): rng = np.random.default_rng(11); rows.append(out(key, x, name, [go(rng, name) for _ in range(N)]))
    if fam == 'G2':
        rep = (b.F['rep'] & b.F['elig'] & (b.F['close'] >= 1.02*b.F['close'].shift())).to_numpy(); good = np.isfinite(s); pool = np.argwhere(rep[i:j+1]); m = []; cnt = int(n.sum()); rng = np.random.default_rng(12)
        for _ in range(N): R = np.full(s.shape, np.nan); q = pool[rng.choice(len(pool), cnt, replace=False)]; R[q[:, 0]+i, q[:, 1]] = rng.random(len(q)); m.append(b.run(R, A, Z, **kw).R.mean())
        rows.append(out(key, x, f'any 2%+ rise after a report ({len(pool)} of them)', m))
    return rows
def ab(a):
    import os; os.chdir(ROOT); import run_ab as ra; from world import T as TT, START, bars, regimes; import signals as X; from engine import run, price_R, pick
    st, cls = a; W, line, _ = ra.world(cls); g = tuple(v[0] for v in X.GRID[st]); base = raw(st, cls)['base']; x = trades(st, cls).R.mean(); up = (line > line.rolling(200).mean()); cnt = base.groupby('sym').size(); rows = []; P = []
    for s, n in cnt.items():
        d = W[s]; b = bars(d); sig, p = X.orders(st, d, cls, d.rs, g); live = d.elig.to_numpy() & (d.index >= TT(START[cls])) & np.isfinite(b['a']) & d.m200.notna().to_numpy(); live[-1] = False; u = up.reindex(d.index, method='ffill').fillna(False).to_numpy(bool)
        c = d.close; tr = (c > d.m50) & (d.m50 > d.m200)
        if st == 'A1': tr &= d.rs >= .8
        if st == 'A2': tr = (c > d.m50) & (d.m50 > d.m150) & (d.m150 > d.m200) & (d.m200 > d.m200.shift(22)) & ((d.rs >= .7) if cls == 'stock' else True)
        if st == 'B1': e = c.ewm(span=20, adjust=False).mean(); tr = (c > d.m50) & (e > e.shift(5)) & (c > e)
        own = (c > d.m200).to_numpy(); P.append((s, n, d, b, p, live, u, tr.to_numpy(bool), own, sig))
    at = np.array([((b['c'][k] - p['sabs'][k])/b['a'][k], (p['tabs'][k] - b['c'][k])/b['a'][k]) for s, n, d, b, p, *_ in P if 'sabs' in p for k in d.index.get_indexer(base[base.sym == s].sig)])
    def go(rng, f, lim):
        T0, T1, RR = [], [], []
        total = sum(n for _, n, *_ in P)
        for s, n, d, b, p, live, u, tr, own, sig in P:
            pool = np.flatnonzero(f(live, u, tr, own)); 
            if not len(pool): continue
            k = min(int(n*(2.2 if lim else 1.15)) + 1, len(pool)); t = np.sort(rng.choice(pool, k, replace=False)); q = {kk: v for kk, v in p.items() if lim or kk != 'lim'}
            if len(at): w = at[rng.integers(0, len(at), len(t))]; sa = np.full(len(d), np.nan); ta = sa.copy(); sa[t] = b['c'][t] - w[:, 0]*b['a'][t]; ta[t] = b['c'][t] + w[:, 1]*b['a'][t]; q |= dict(sabs=sa, tabs=ta, mid=None)
            z = run(b, t, **q); z = z[np.sort(rng.permutation(len(z))[:n])] if len(z) > n else z
            if len(z): T0.append(b['day'][z[:, 1].astype(int)]); T1.append(b['day'][z[:, 2].astype(int)]); RR.append(price_R(z, b['day'], cls)[0])
        t0, t1, r = map(np.concatenate, (T0, T1, RR)); o = np.lexsort((rng.random(len(t0)), t0)); return r[o][pick(t0[o], t1[o], 8, 99)].mean()
    V = {'any day (builder)': (lambda l, u, t, w: l, False), 'market above its 200-day': (lambda l, u, t, w: l & u, False), 'own price above its 200-day': (lambda l, u, t, w: l & w, False), 'same trend filter, no trigger': (lambda l, u, t, w: l & t, False)}
    if st == 'A1': V |= {'same trend filter and limit order, no RSI': (lambda l, u, t, w: l & t, True), 'any day, with the limit order': (lambda l, u, t, w: l, True)}
    for name, (f, lim) in V.items(): rng = np.random.default_rng(11); rows.append(out(f'{st} {cls}', x, name, [go(rng, f, lim) for _ in range(N)]))
    return rows
def job(a): return team(a) if isinstance(a, str) else ab(a)
if __name__ == '__main__':
    with ProcessPoolExecutor(5) as ex: D = pd.DataFrame([r for x in ex.map(job, [('A1', 'stock'), 'T1', 'T2', 'T3', 'T4', 'T5', ('A2', 'metal'), ('B1', 'metal'), ('A2', 'stock'), ('A3', 'index'), ('A2', 'crypto')]) for r in x])
    show(D); D.round(4).to_csv(pathlib.Path(__file__).parent/'out_twins.csv', index=False)
