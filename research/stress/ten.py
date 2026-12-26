"""Ten methods and their accuracy, terms in PROTOCOL.md. Usage: ten.py size|worlds|rest"""
import sys; MODE = sys.argv[1]; sys.argv = ['x', 'none']; exec(open('research/stress/run.py', encoding='utf-8').read().split("if __name__")[0])
KW = dict(k=2.5, hold=10, per=3, slots=8); START = '2005-02-01'; P_EDGE = float(open('research/stress/edge.txt').read()) if os.path.exists('research/stress/edge.txt') else .2
def pool_of(F, n):
    c, el, rs = F['close'], F['elig'], F['rs']; up = el & (c > F['ma50']) & (F['ma50'] > F['ma200']); mok = F['mok'].to_numpy(bool)[:, None]
    return dict(RSI2=lambda: up & (rs >= .8), DIP=lambda: el & mok, DOWN3=lambda: up & (rs >= .7) & mok, GAP=lambda: el & mok, STOCH=lambda: el & (c > F['ma200']) & (rs >= .85) & mok, FAKE=lambda: up & (rs >= .7) & mok)[n]().to_numpy(bool)
def days_ok(F, pool): i = np.arange(len(pool)); return np.flatnonzero(pool.any(1) & (i >= F['close'].index.searchsorted(pd.Timestamp(START))))
def make(F, seed, real):
    """signals of one made-up strategy: {day: [shares]}"""
    rng = np.random.default_rng(seed); pool = pool_of(F, 'FAKE'); ok = days_ok(F, pool); C, O = F['close'].to_numpy(float), F['open'].to_numpy(float); q = {}
    for d in rng.choice(ok, min(1000, len(ok)), replace=False):
        j = rng.permutation(np.flatnonzero(pool[d])); pick = list(j[:2])
        if real and d + 11 < len(C):
            up = [x for x in j if C[d+10, x] > O[d+1, x]*1.02]; pick = [up[rng.integers(len(up))] if up and rng.random() < P_EDGE else x for x in pick]
        q[int(d)] = [int(x) for x in dict.fromkeys(pick)]
    return q
def go(P, A, q, **kw): return pd.DataFrame(G['simulate'](P, A, q, None, **{**KW, **kw}), columns=['s', 'a', 'R', 'cost'])
def luck(t, days):
    g = t.groupby(days[t.a].to_period('M')).R.agg(['sum', 'count']).to_numpy(); b = g[np.random.default_rng(7).integers(0, len(g), (10000, len(g)))].sum(1); return np.quantile(b[:, 0]/b[:, 1], [.05, .95])
def blocks(t, days): y = days[t.a].year; return [t.R[(y >= u) & (y < u + 3)].mean() for u in range(2005, 2026, 3)]
def walk(T, days):
    """T: setting -> trades; the first key is the middle one"""
    out = {}; Y = {k: (days[t.a].year.to_numpy(), t.R.to_numpy()) for k, t in T.items()}; keys = list(T)
    for y in range(2010, 2027):
        sc = [r[(yr >= y-5) & (yr < y)] for yr, r in Y.values()]; sc = [x.mean() if len(x) >= 20 else -9 for x in sc]; k = keys[int(np.argmax(sc))]; yr, r = Y[k]; out[y] = r[yr == y]
    a = np.concatenate(list(out.values())); m = [v.mean() for v in out.values() if len(v)]; return a.mean(), np.mean(np.array(m) > 0)
def monkeys(F, n, q, sim, runs=200, seed=5):
    pool = pool_of(F, n); ok = days_ok(F, pool); size = [min(len(v), 10) for v in q.values()]; rng = np.random.default_rng(seed); r = []
    for _ in range(runs): r.append(np.mean([x[2] for x in sim({int(d): [int(j) for j in rng.permutation(np.flatnonzero(pool[d]))[:m]] for d, m in zip(rng.choice(ok, min(len(size), len(ok)), replace=False), size)})]))
    return np.array(r)
S = [(r, i) for r in (0, 1) for i in range(30)]
def init10():
    global W0, F0, Q, P0, A0; import lib; W0 = lib.panel('stock'); F0 = prep(W0); P0, A0 = px(F0), F0['atr'].to_numpy(float); Q = {(r, i): make(F0, 500 + 100*r + i, r) for r, i in S}
def world(a):
    kind, i = a
    if kind == 'messy':
        rng = np.random.default_rng(3000 + i); out = {}
        for s, q in Q.items(): t = go(P0, A0, {d: [j for j in v if rng.random() > .2] for d, v in q.items()}); out[s] = (t.R - t.cost*rng.random(len(t))).mean()
    else:
        F = prep((scramble if kind == 'scramble' else noisy)(W0, np.random.default_rng((1000 if kind == 'scramble' else 2000) + i))); P, A = px(F), F['atr'].to_numpy(float); out = {s: go(P, A, q).R.mean() for s, q in Q.items()}
    return [(kind, i, *s, v) for s, v in out.items()]
def strat(s):
    q = Q[s]; days = F0['close'].index; t = go(P0, A0, q); T = {(2.5, 10): t} | {(k, h): go(P0, A0, q, k=k, hold=h) for k in (2, 2.5, 3) for h in (7, 10, 13) if (k, h) != (2.5, 10)}; w = walk(T, days); lo = luck(t, days)[0]
    m = monkeys(F0, 'FAKE', q, lambda y: G['simulate'](P0, A0, y, None, **KW), 100, 9 + s[1]); return dict(real=s[0], i=s[1], n=len(t), R=t.R.mean(), M2=np.mean(m < t.R.mean()), M3a=w[0], M3b=w[1], M8=np.mean([x.R.mean() > 0 for x in T.values()]), M9=lo, M10=sum(b > 0 for b in blocks(t, days)))
def rule10(n):
    F, days = F0, F0['close'].index; t = one(F, n, *MID[n]); s, leave, A, kw = rule(F, n, *MID[n]); q = signals(F, s, START); X = None if leave is None else leave.to_numpy(bool)
    T = {MID[n]: t} | {g: one(F, n, *g) for g in itertools.product(*GRID[n]) if g != MID[n]}; w = walk(T, days); m = monkeys(F, n, q, lambda y: G['simulate'](P0, A, y, X, **kw)); lo = luck(t, days)
    return dict(rule=n, n=len(t), R=t.R.mean(), random=m.mean(), M2=np.mean(m < t.R.mean()), M3a=w[0], M3b=w[1], M8=np.mean([x.R.mean() > 0 for x in T.values()]), M9=lo[0], hi=lo[1], M10=sum(b > 0 for b in blocks(t, days)), blocks=[round(float(b), 3) for b in blocks(t, days)])
def other(lab):
    import lib; F = prep(lib.panel('mid') if lab == '51-200' else ranks(200, 500)); P, A = px(F), F['atr'].to_numpy(float); return [(lab, r, i, go(P, A, make(F, 7000 + 100*r + i, r)).R.mean()) for r, i in S] + [(lab, n, 0, len(t), 100*(t.R > 0).mean(), t.R.mean()) for n, t in allfive(F).items()]
if __name__ == '__main__':
    D = 'research/stress/'
    if MODE == 'size':
        init10(); base = np.mean([go(P0, A0, make(F0, 90 + i, 0)).R.mean() for i in range(12)]); print('fake average', round(base, 3))
        for p in (.05, .1, .15, .2, .3):
            P_EDGE = p; print(p, round(np.mean([go(P0, A0, make(F0, 90 + i, 1)).R.mean() for i in range(12)]) - base, 3), flush=True)
    elif MODE == 'worlds':
        with Pool(9, init10) as p: r = p.map(world, [(k, i) for k in ('scramble', 'noise', 'messy') for i in range(100)], chunksize=2)
        pd.DataFrame([y for x in r for y in x], columns=['kind', 'run', 'real', 'i', 'R']).to_csv(D + 'worlds.csv', index=False); print('worlds done')
    elif MODE == 'rest':
        with Pool(7, init10) as p: a = p.map_async(strat, S, chunksize=1); b = p.map_async(rule10, NAMES, chunksize=1); pd.DataFrame(a.get()).to_csv(D + 'made_up.csv', index=False); pd.DataFrame(b.get()).to_csv(D + 'rules10.csv', index=False)
        print('rest done')
    elif MODE == 'other':
        with Pool(2) as p: r = p.map(other, ['51-200', '201-500'], chunksize=1)
        pd.DataFrame([y for x in r for y in x]).to_csv(D + 'other.csv', index=False); print('other done')
