"""Main backtest of the Minervini + dips portfolio. Usage: python backtest.py  (writes reports/backtest.json)"""
import json, pickle, pathlib, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from falcon import build, engine
from falcon.strategies import letter
T = pd.Timestamp; S = build.STRATS; W = {k: v for k, v in S.items() if k != 'stock'}
END = T('2026-12-18'); PK = pathlib.Path('data/cache/books.pkl')

def load(broad=False):
    f = PK.with_name('broad.pkl') if broad else PK
    if not f.exists(): pickle.dump(build.books(broad=broad), open(f, 'wb'))
    return pickle.load(open(f, 'rb'))
B = None
def job(a):
    global B
    name, which, strats, start, end, kw, seed, cost = a
    B = B or {}; B.setdefault(which, load(which == 'broad')); b = B[which]
    b = {k: v for k, v in b.items() if v.cls in strats}; old = {k: dict(v) for k, v in engine.COST.items()}
    for v in engine.COST.values(): [v.__setitem__(k, v[k]*cost) for k in v]
    c, t = engine.run(b, engine.signals(b, strats, np.random.default_rng(seed)), T(start), T(end), **kw)
    engine.COST.update(old); return name, seed, c, t

if __name__ == '__main__':
    load(); load(True); J = []; add = lambda n, w, s, a, e='2026-12-18', kw={}, seed=0, cost=1: J.append((n, w, s, a, e, kw, seed, cost))
    full, world = '2024-08-01', '2006-01-01'
    add('FULL incl. stocks', 'ftmo', S, full); add('FULL 2x costs', 'ftmo', S, full, cost=2)
    add('WORLD no stocks', 'ftmo', W, world); add('WORLD 2x costs', 'ftmo', W, world, cost=2)
    add('WORLD 2006-2017', 'ftmo', W, world, '2017-12-31'); add('WORLD 2018-2026', 'ftmo', W, '2018-01-01')
    add('WORLD trail always', 'ftmo', W, world, kw=dict(trail_always=True)); add('WORLD 0.5% risk', 'ftmo', W, world, kw=dict(risk=.005)); add('FULL 0.5% risk', 'ftmo', S, full, kw=dict(risk=.005))
    big = dict(max_open=999, risk=.0001)
    for cls, st, w in [('stock', 'trend', 'ftmo'), ('stock', 'trend', 'broad'), ('metal', 'trend', 'ftmo'), ('index', 'trend', 'ftmo'), ('crypto', 'trend', 'ftmo')]:
        a = full if cls == 'stock' else world; add(f'{w}/{cls}/{st}', w, {cls: (st,)}, a, kw=big)
        for s in range(10): add(f'{w}/{cls}/random', w, {cls: ('random',)}, a, kw=big, seed=s)
    for cls, st, w in [('stock', 'rsi2dip', 'ftmo'), ('stock', 'rsi2dip', 'broad'), ('stock', 'kote', 'ftmo'), ('stock', 'kote', 'broad'), ('metal', 'kote', 'ftmo'), ('index', 'kote', 'ftmo'), ('crypto', 'kote', 'ftmo')]:
        add(f'{w}/{cls}/{st}', w, {cls: (st,)}, full if cls == 'stock' else world, kw=big)
    with ProcessPoolExecutor(8) as ex: R = list(ex.map(job, J))
    out = {}; rnd = {}
    for n, seed, c, t in R:
        s = engine.stats(c, t)
        if n.endswith('random'): rnd.setdefault(n, []).append(s); continue
        out[n] = s
    print(pd.DataFrame(out).T.to_string())
    print('\nRANDOM ENTRY (10 seeds)'); [print(f"{n:24s} n={np.mean([x['trades'] for x in v]):.0f} avgR {np.mean([x['avgR'] for x in v]):+.3f} (range {min(x['avgR'] for x in v):+.3f}..{max(x['avgR'] for x in v):+.3f}) win {np.mean([x['win'] for x in v]):.0f}%") for n, v in rnd.items()]
    for n in ('WORLD no stocks', 'FULL incl. stocks'):
        c, t = next((c, t) for m, _, c, t in R if m == n); y = c.equity.groupby(c.index.year).last(); y = y/y.shift().fillna(1) - 1
        print('\n'+n, 'by year %:', {k: round(100*v, 1) for k, v in y.items()}); print(t.groupby(['cls', 'strat']).R.agg(['count', 'mean', 'sum']).round(2).to_string())
    a = pd.concat([t for n, _, c, t in R if n in ('broad/stock/trend', 'broad/stock/rsi2dip', 'broad/stock/kote', 'ftmo/metal/trend', 'ftmo/index/trend', 'ftmo/crypto/trend', 'ftmo/metal/kote', 'ftmo/index/kote', 'ftmo/crypto/kote')])
    a['g'] = a.grade.map(letter); print('\nDO GRADES WORK?'); print(a.groupby(['strat', 'g']).R.agg(['count', 'mean', lambda x: (x > 0).mean()]).round(2).to_string())
    json.dump(dict(stats=out, random={n: float(np.mean([x['avgR'] for x in v])) for n, v in rnd.items()}), open('reports/backtest.json', 'w'), indent=1)
