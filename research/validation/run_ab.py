"""First-brief and Velotrade strategies on daily bars: original, 27-setting grid, random twins, nine single changes, and the check against the older engine. -> data/cache/val/AB_*.pkl"""
import pickle, time, zlib
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from world import *
JOBS = [(s, c) for s in X.GRID for c in ('stock', 'metal', 'index', 'crypto') if not (s == 'A1' and c != 'stock')]
WORLD = {}
def world(cls, flip=False):
    if (cls, flip) not in WORLD: WORLD[cls, flip] = load(cls, flip)
    return WORLD[cls, flip]
def table(z, s, d, b, cls, flip, cfg):
    R, c = price_R(z, b['day'], cls); t, j, k = z[:, :3].astype(int).T; ix = d.index; return pd.DataFrame(dict(cfg=cfg, sym=s, d=-1 if flip else 1, sig=ix[t], entry_date=ix[j], exit_date=ix[k], e=abs(z[:, 3]), r=z[:, 4], px=abs(z[:, 5]), R=R, cost=c, rank=d['rank'].to_numpy()[t], open=z[:, 6]))
def trades(st, cls, g, change=None, flip=False, name=None):
    """All trades of one setting in one class. change(d, p) -> (extra condition, new settings)."""
    W, line, _ = world(cls, flip); out = []
    for s, d in W.items():
        b = bars(d, flip); sig, p = X.orders(st, d, cls, d.rs, g); p = turn(p, d) if flip else p; sig = sig & d.elig.to_numpy() & (d.index >= T(START[cls]))
        if change: ok, new = change(d, p, b); p = {**p, **new}; sig = sig if ok is None else sig & ok
        if not sig.any(): continue
        z = run(b, sig, **p)
        if len(z): out.append(table(z, s, d, b, cls, flip, name or str(g)))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=['cfg', 'sym', 'd', 'sig', 'entry_date', 'exit_date', 'e', 'r', 'px', 'R', 'cost', 'rank', 'open'])
def twins(st, cls, base, runs=200):
    """Random twin: per market the same number of trades on random tradable days, stops and targets drawn in ATR from the real trades, same exits, same 8 places."""
    W, _, _ = world(cls); g = tuple(v[0] for v in X.GRID[st]); rng = np.random.default_rng(zlib.crc32((st + cls).encode())); out = np.zeros(runs); cnt = base.groupby('sym').size(); P = []; at = []
    for s, n in cnt.items():
        d = W[s]; b = bars(d); sig, p = X.orders(st, d, cls, d.rs, g); q = {k: np.asarray(v, float) if np.ndim(v) else v for k, v in p.items() if k not in ('lim',)}; pool = np.flatnonzero(d.elig.to_numpy() & (d.index >= T(START[cls])) & np.isfinite(b['a']) & np.isfinite(d.m50.to_numpy())); pool = pool[pool < len(d) - 1]; P.append((s, n, d, b, q, pool))
        if 'sabs' in p: i = d.index.get_indexer(base[base.sym == s].sig); at += [((b['c'][x] - q['sabs'][x])/b['a'][x], (q['tabs'][x] - b['c'][x])/b['a'][x], (q['mid'][x] - b['c'][x])/b['a'][x]) for x in i]
    at = np.array(at)
    for m in range(runs):
        T0, T1, RR, K = [], [], [], []
        for s, n, d, b, q, pool in P:
            t = np.sort(rng.choice(pool, min(int(n*1.15) + 1, len(pool)), replace=False)); y = dict(q)
            if len(at): u = at[rng.integers(0, len(at), len(t))]; nn = lambda: np.full(len(d), np.nan); a = nn(); w = nn(); h = nn(); a[t] = b['c'][t] - u[:, 0]*b['a'][t]; w[t] = b['c'][t] + u[:, 1]*b['a'][t]; h[t] = b['c'][t] + u[:, 2]*b['a'][t]; y |= dict(sabs=a, tabs=w, mid=h)
            z = run(b, t, **y)[:n]
            if len(z): T0.append(b['day'][z[:, 1].astype(int)]); T1.append(b['day'][z[:, 2].astype(int)]); RR.append(price_R(z, b['day'], cls)[0])
        t0, t1, r = map(np.concatenate, (T0, T1, RR)); o = np.lexsort((rng.random(len(t0)), t0)); out[m] = r[o][pick(t0[o], t1[o], 8, 99)].mean()
    return out
def changes(st, cls):
    line = world(cls)[1]; G = regimes(line); on = lambda d, v: v.reindex(d.index, method='ffill').fillna(False).to_numpy(bool)
    return dict(M1=lambda d, p, b: (on(d, G.up > 0), {}), M2=lambda d, p, b: (on(d, G.vol == 'low'), {}), M3=lambda d, p, b: (None, dict(be=2.)), M4=lambda d, p, b: (None, dict(tp=(2, 4, 6), fr=(1/3, 1/3, 1/3), be=2., late_trail=False if st != 'A2' else True, tabs=None, mid=None, tcap=INF)),
        M5=lambda d, p, b: (None, dict(hold=min(10, p.get('hold', 10**6)) if p.get('hold') != 10 else 5)), M6=lambda d, p, b: (None, dict(delay=1)), M7=lambda d, p, b: (None, dict(sabs=b['c'] - 1.5*(b['c'] - np.asarray(p['sabs']))) if 'sabs' in p else dict(sdist=1.5*np.asarray(p['sdist'], float), cap=1.5*p.get('cap', INF))),
        M8=lambda d, p, b: (None, dict(atr_trail=3., X=None, Tr=np.full(len(d), -INF), Tr2=np.full(len(d), -INF), tabs=None, mid=None, tcap=INF, tp=(0, 0, 0), fr=(0, 0, 0), hold=60)))
def old_engine(st, cls, new):
    """Agreement with falcon/engine.py on the original rule: same entries, same result. Stocks use falcon's own rule columns with this strength rank."""
    from falcon import engine as E, velotrade; from falcon.strategies import features
    W, _, _ = world(cls); key = {'A1': 'rsi2dip', 'A2': 'trend', 'A3': 'kote'}.get(st) or 'v_' + velotrade.NAMES[int(st[1]) - 1]; B = {}; sig = {}; keep = dict(E.COST[cls]); E.COST[cls].update(spread=2*COST[cls][0], comm=0, swap=COST[cls][1]*365)
    names = sorted(new.sym.unique())[:40]
    for s in names:
        d = W[s]; f = features(d[['open', 'high', 'low', 'close', 'volume']], cls, d.rs if cls == 'stock' else None)
        f = velotrade.add(f) if st[0] == 'B' else f; b = E.Book(s, cls, f); B[s] = b
        for i in np.flatnonzero(f[key].to_numpy(bool) & d.elig.to_numpy() & (d.index >= T(START[cls]))): sig.setdefault(d.index[i], []).append((0., s, key, int(i)))
    _, o = E.run(B, sig, T(START[cls]), T('2027-01-01'), risk=1e-7, max_open=10**6); E.COST[cls].update(keep); a = new[new.sym.isin(names) & (new.open == 0)]; m = a.merge(o, on=['sym', 'entry_date'], how='outer', suffixes=('', '_o'), indicator=True); b = m[m._merge == 'both']
    return dict(new=len(a), old=len(o), same_entry=len(b), same_R=int(((b.R - b.R_o).abs() < .02).sum()), R_new=a.R.mean(), R_old=o.R.mean())
def job(a):
    st, cls = a; t0 = time.time(); g0 = tuple(v[0] for v in X.GRID[st]); G = [trades(st, cls, g) for g in product(*X.GRID[st])]; base = G[0]; res = dict(strategy=st, cls=cls, base_cfg=str(g0), all=pd.concat(G, ignore_index=True), base=base)
    res['twins'] = twins(st, cls, base) if len(base) >= 20 else np.array([]); res['mods'] = {k: trades(st, cls, g0, f, name=k) for k, f in changes(st, cls).items()}; res['mods']['M9'] = trades(st, cls, g0, flip=True, name='M9'); res['agree'] = old_engine(st, cls, base) if len(base) else {}
    pickle.dump(res, open(OUT/f'AB_{st}_{cls}.pkl', 'wb')); return f"{st} {cls:7s} base {len(base):5d} trades {base.R.mean():+.3f}R grid up {np.mean([x.R.mean() > 0 for x in G if len(x)]):.0%} | {({k: round(v, 3) for k, v in res['agree'].items()})} | {time.time() - t0:.0f}s"
if __name__ == '__main__':
    strength(); only = sys.argv[1:]
    with ProcessPoolExecutor(8) as ex:
        for m in ex.map(job, [j for j in JOBS if not only or j[0] in only or j[1] in only], chunksize=1): print(m, flush=True)
