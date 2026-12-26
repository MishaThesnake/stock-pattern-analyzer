"""US stock test on 2011-2026 daily data. Usage: python scripts/fetch_long.py, then python stocks17y.py  (writes reports/stocks17y_*.csv)

The rules were settled on data from Jul 2023 on, so 2011 to Jun 2023 is history the stock setups had not been tested on.
"""
import pathlib, pickle, sys
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from falcon import data, velotrade
from falcon.engine import COST, Book, run, signals, stats
from falcon.strategies import features, rs_rank
T = pd.Timestamp; PK = pathlib.Path('data/cache/long.pkl'); A, MID, END = '2011-01-03', '2023-06-30', '2026-12-18'
SETUPS = ('trend', 'rsi2dip', 'kote') + tuple('v_'+x for x in velotrade.NAMES)
PERIODS = {'all': (A, END), 'unseen 2011-Jun 2023': (A, MID), 'Jul 2023-2026': ('2023-07-01', END)}

def make(a):
    t, d, rs, reg = a; b = Book(t, 'stock', velotrade.add(features(d, 'stock', rs, reg)))
    b.f['anyday'] = b.f.ma200.notna(); b.f['updays'] = (b.f.close > b.f.ma50) & (b.f.ma50 > b.f.ma200) & (b.f.rs >= .8)
    b.f = b.f[['template', 'anyday', 'updays', 'close', *SETUPS, *('g_'+s for s in SETUPS)]].copy(); return b

def build():
    raw = data.stocks_long(); closes = pd.DataFrame({t: d.close for t, d in raw.items()}); rs = rs_rank(closes)
    mkt = closes.pct_change(fill_method=None).mean(axis=1).add(1).cumprod(); m = mkt.rolling(200).mean(); reg = (mkt > m).where(m.notna())
    with ProcessPoolExecutor(6) as ex: B = list(ex.map(make, [(t, d, rs[t], reg) for t, d in raw.items()], chunksize=8))
    pickle.dump(({b.sym: b for b in B}, mkt, data.ftmo_stocks(raw)), open(PK, 'wb'))

G = None
def books(which):
    global G
    G = G or pickle.load(open(PK, 'rb')); b, mkt, names = G
    return (b if which == 'broad' else {t: b[t] for t in names.values()}), mkt

def rand_sig(b, st, pool, rng):
    """Same rules and same number of entries per stock, on random days from `pool`."""
    out = {}
    for x in b.values():
        p = np.flatnonzero(x.f[pool]); n = min(int(x.f[st].sum()), len(p))
        for i in rng.choice(p, n, replace=False) if n else []: out.setdefault(x.f.index[i], []).append((float(rng.random()), x.sym, st, int(i)))
    for v in out.values(): v.sort(key=lambda q: (-q[0], q[1]))
    return out

def job(a):
    name, which, sts, per, cost, seed, pool, kw = a; b, mkt = books(which); old = dict(COST['stock']); s, e = map(T, PERIODS[per])
    for k in old: COST['stock'][k] = old[k]*cost
    sig = signals(b, {'stock': sts}) if pool is None else rand_sig(b, sts[0], pool, np.random.default_rng(seed))
    c, t = run(b, sig, s, e, **kw); COST['stock'].update(old)
    if len(t):      # each trade's price move minus the average stock's move over the same days (prior close to prior close)
        m = mkt.shift(); t['excess'] = 100*((t.exit/t.entry - 1) - (m.reindex(t.exit_date).to_numpy()/m.reindex(t.entry_date).to_numpy() - 1))
    return (name, which, per, cost, seed), c, t

def ci(t, n=2000):
    """90% range of avgR, resampling whole months because trades bunch together in sell-offs."""
    g = t.groupby(t.entry_date.dt.to_period('M')).R.agg(['sum', 'count']).to_numpy(); r = np.random.default_rng(0)
    x = g[r.integers(0, len(g), (n, len(g)))].sum(axis=1); return np.percentile(x[:, 0]/x[:, 1], [5, 95]).round(3)

if __name__ == '__main__':
    if not PK.exists() or 'rebuild' in sys.argv: build()
    big = dict(max_open=9999, risk=1e-5); J = []
    for w in ('ftmo', 'broad'):
        for s in SETUPS:
            for p in PERIODS: J.append((s, w, (s,), p, 1, 0, None, big))
            J.append((s, w, (s,), 'all', 2, 0, None, big))
        for s, pool in (('trend', 'template'), ('rsi2dip', 'updays'), ('kote', 'anyday')):
            J += [('random '+s, w, (s,), 'all', 1, i, pool, big) for i in range(10 if w == 'ftmo' else 3)]
    for n, sts in {'dips (kote+rsi2)': ('kote', 'rsi2dip'), 'kote only': ('kote',), 'rsi2 only': ('rsi2dip',), 'trend only': ('trend',), 'all three': ('trend', 'rsi2dip', 'kote')}.items():
        for p in PERIODS: J.append(('PF '+n, 'ftmo', sts, p, 1, 0, None, {}))
        J += [('PF '+n, 'ftmo', sts, 'all', 2, 0, None, {}), ('PF half risk '+n, 'ftmo', sts, 'all', 1, 0, None, dict(risk=.005))]
    J += [('PF random '+s, 'ftmo', (s,), 'all', 1, i, pool, {}) for s, pool in (('trend', 'template'), ('rsi2dip', 'updays'), ('kote', 'anyday')) for i in range(10)]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(job, J))
    rows = []; years = {}; per_trade = {}
    for (n, w, p, k, seed), c, t in R:
        s = stats(c, t); pf = n.startswith('PF')
        if not pf: s.pop('pct_yr'); s.pop('maxdd'); s.pop('per_week'); s['excess_pct'] = round(t.excess.mean(), 2)
        if not pf and 'random' not in n: s['lo'], s['hi'] = ci(t)
        rows.append(dict(name=n, universe=w, period=p, cost=k, seed=seed, **s))
        if p == 'all' and k == 1 and seed == 0 and 'random' not in n:
            if pf: y = c.equity.groupby(c.index.year).last(); years[n] = (100*(y/y.shift().fillna(1) - 1)).round(1)
            elif n in ('trend', 'rsi2dip', 'kote'): per_trade[f'{w} {n}'] = t.groupby(t.entry_date.dt.year).R.mean().round(2)
    d = pd.DataFrame(rows); d.to_csv('reports/stocks17y_summary.csv', index=False)
    g = d[(d.universe == 'broad') & (d.cost == 1) & ~d.name.str.contains('random')].pivot(index='name', columns='period'); full, old, new = PERIODS
    pd.DataFrame(dict(market='stock', n=g['trades'][full], win=g['win'][full], avgR=g['avgR'][full], se=((g['hi'][full] - g['lo'][full])/3.29).round(3),
                      early=g['avgR'][old], late=g['avgR'][new])).rename_axis('strat').to_csv('reports/stock_table.csv')     # used by falcon/grades.py
    pd.set_option('display.width', 250); r = d.name.str.contains('random'); pf = d.name.str.startswith('PF')
    print(d[~pf & ~r].drop(columns=['seed', 'pct_yr', 'maxdd', 'per_week']).to_string(index=False))
    print('\nRANDOM DAYS, per trade'); print(d[~pf & r].groupby(['universe', 'name'])[['trades', 'win', 'avgR', 'excess_pct']].mean().round(3).to_string())
    print('\nACCOUNT, 46 FTMO stocks, 1% risk, max 8 open'); print(d[pf & ~r].drop(columns=['seed', 'universe', 'excess_pct', 'lo', 'hi']).to_string(index=False))
    print(d[pf & r].groupby('name')[['trades', 'win', 'avgR', 'pct_yr', 'maxdd']].agg(['mean', 'min', 'max']).round(2).to_string())
    y = pd.DataFrame(years); y.to_csv('reports/stocks17y_years.csv'); print('\nYEAR BY YEAR %'); print(y.to_string())
    print('\navgR BY YEAR'); print(pd.DataFrame(per_trade).to_string())
