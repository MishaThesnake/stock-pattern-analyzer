"""Tests the four strategies in the owner's manual (knowledge/four_strategies.md) on XAUUSD, EURUSD, GBPUSD, USDJPY. Rules: falcon/fx.py.
Usage: python manual4.py run      every configuration, all trades -> data/cache/manual4_trades.parquet, summary -> reports/manual4_all.csv
       python manual4.py judge    picks on 2005-2016, judges on 2017-2026 -> reports/manual4_*.csv
       python manual4.py unseen   the judged picks on eight other markets

PASS MARKS, fixed before any result was seen:
 1. For each strategy and market, the configuration with the best t-value on entries up to 2016-12-31 (60+ trades) is the ONE pick.
 2. Its 2017-2026 trades must have: average R above 0 with the 90% range above 0, above 0 at double costs, above 0 in both halves,
    and a better average than random entries with the same side, stop size and exit.
 3. A pick that passes must also average above 0 on eight markets that were not used to choose it.
There are 16 strategy and market pairs, so about one false pass at step 2's range test is expected by luck alone."""
import sys
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from falcon import fx
from stocks17y import ci
T = pd.Timestamp; SPLIT, HALF = T('2017-01-01'), T('2022-01-01'); SYMS = ['XAUUSD', 'EURUSD', 'GBPUSD', 'USDJPY']; NEW = ['AUDUSD', 'USDCAD', 'USDCHF', 'NZDUSD', 'EURJPY', 'GBPJPY', 'EURGBP', 'XAGUSD']
OUT = 'data/cache/manual4_trades.parquet'; KEY = ['strategy', 'tf', 'entry', 'a', 'b', 'c', 'exit']

def costs(sym, short, price):
    """% of price, using the latest price because swap points are today's. Commission is $5 a lot, read as the round trip. A positive swap is counted as zero, so the test never earns interest."""
    s = pd.read_csv('knowledge/ftmo_fx.csv').set_index('symbol').loc[sym]; spread = fx.SPREAD.get(sym, .04 if sym == 'XAGUSD' else fx.OTHER)
    comm = s.commission if s.commission_type == 'percent' else 100*5/2/100000/(price if sym[3:] == 'USD' else 1)
    return dict(side=spread/2 + comm, swap=100*max(0., -(s.swap_short if short else s.swap_long))*10.**-int(s.digits)/price)

def frame(a):
    sym, tf, short, only = a; h = fx.hourly(sym); f = fx.Frame(h, tf, short); cost = costs(sym, short, float(h.close.iloc[-1])); rows, info = [], []; ix = f.d.index
    for st, rule in fx.RULES.items():
        if tf not in fx.TFS[st]: continue
        for k, q in rule(f).items():
            k = (*k, '', '', '')[:4]
            for how in fx.EXITS[st]:
                key = (st, tf, *k, how)
                if only is not None and key not in only: continue
                t = fx.trades(f, q, how, cost)
                if t: x = np.array(t); rows.append(pd.DataFrame(dict(zip(KEY, key)) | dict(sym=sym, short=short, entry_date=ix[x[:, 0].astype(int)], exit_date=ix[x[:, 1].astype(int).clip(max=len(ix)-1)], R=x[:, 2], cost=x[:, 3])))
    d = pd.concat(rows) if rows else pd.DataFrame(); return d.astype({c: 'category' for c in KEY + ['sym']}) if len(d) else d

def collect(syms, only=None):
    J = [(s, tf, sh, only) for tf in ('4H', 'D') for s in syms for sh in (False, True)]
    with ProcessPoolExecutor(8) as ex: d = pd.concat([x.astype({c: str for c in KEY + ['sym']}) for x in ex.map(frame, J) if len(x)], ignore_index=True)
    return d

def measure(t):
    """Every number the manual asks for. Drawdown and yearly return use 0.5% risk a trade, added up at each exit."""
    R = t.R; w, l = R[R > 0], R[R <= 0]; lo, hi = ci(t) if len(t) >= 30 else (np.nan, np.nan); e = t.sort_values('exit_date'); eq = (1 + .005*e.R).cumprod(); y = max((t.exit_date.max() - t.entry_date.min()).days/365.25, .1); run = (e.R <= 0).astype(int); n = len(t); p = len(w)/n; z = 1.645
    half = z*np.sqrt(p*(1-p)/n + z*z/4/n/n)/(1 + z*z/n); mid = (p + z*z/2/n)/(1 + z*z/n)
    return dict(trades=n, win=100*p, win_lo=100*(mid-half), win_hi=100*(mid+half), avg_win=w.mean(), avg_loss=l.mean(), avgR=R.mean(), lo90=lo, hi90=hi, avgR_2x=(R - t.cost).mean(), avgR_free=(R + t.cost).mean(), pf=w.sum()/-l.sum() if l.sum() < 0 else np.nan,
                pct_yr=100*(eq.iloc[-1]**(1/y) - 1), maxdd=100*(eq/eq.cummax().clip(lower=1) - 1).min(), days=(t.exit_date - t.entry_date).dt.total_seconds().mean()/86400, lose_run=int(run.groupby((run == 0).cumsum()).sum().max()))

def table(d, by):
    """Fast summary of every configuration."""
    g = d.assign(w=d.R > 0, x=d.R - d.cost, f=d.R + d.cost).groupby(by, observed=True); s = g.agg(trades=('R', 'size'), win=('w', 'mean'), avgR=('R', 'mean'), sd=('R', 'std'), avgR_2x=('x', 'mean'), avgR_free=('f', 'mean')); s['win'] *= 100; s['t'] = s.avgR/(s.sd/np.sqrt(s.trades)); return s.drop(columns='sd')

def random_entries(key, sym, start, t, seeds=20):
    """Same side, count, stop size (in ATR), exit and market, but random bars."""
    st, tf, *k, how = key; h = fx.hourly(sym); out = []
    for short in (False, True):
        f = fx.Frame(h, tf, short); q = next(v for kk, v in fx.RULES[st](f).items() if (*kk, '', '', '')[:4] == tuple(k)); n = int((t.short == short).sum()); i = q['t'][q['t'] >= 260]; px = f.c[i] if q['price'] is None else q['price'][q['t'] >= 260]
        d = (px - q['stop'][q['t'] >= 260])/f.A[i]; g = None if q['tgt'] is None else (q['tgt'][q['t'] >= 260] - px)/f.A[i]; ok = (d >= .5) & (d <= 8) & ((g > 0) if how in ('level', 'mean', 'half mean + 2R') else True); d, g = d[ok], None if g is None else g[ok]; pool = np.flatnonzero((f.d.index >= start) & np.isfinite(f.A))
        if 'mean' in how: pool = pool[f.c[pool] < q['dyn'][pool]]
        if not n or not len(d): continue
        for s in range(seeds):
            r = np.random.default_rng(s); b = np.sort(r.choice(pool, n, replace=False)); z = r.integers(0, len(d), n); o = dict(t=b, kind='open', price=None, life=1, stop=f.c[b] - d[z]*f.A[b], tgt=None if g is None else q['dyn'][b] if 'mean' in how else f.c[b] + g[z]*f.A[b], dyn=q['dyn']); out += [x[2] for x in fx.trades(f, o, how, costs(sym, short, float(h.close.iloc[-1])))]
    return np.mean(out) if out else np.nan

def judge_one(a):
    st, sym, key, t = a; new = t[t.entry_date >= SPLIT]; old = t[t.entry_date < SPLIT]; m = measure(new); r = random_entries(key, sym, SPLIT, new); h1, h2 = new[new.entry_date < HALF].R.mean(), new[new.entry_date >= HALF].R.mean(); ok = [m['lo90'] > 0, m['avgR_2x'] > 0, h1 > 0 and h2 > 0, m['avgR'] > r]
    return dict(zip(KEY, key)) | dict(sym=sym, picked_avgR=old.R.mean(), picked_trades=len(old)) | m | dict(random=r, half1=h1, half2=h2, range_ok=ok[0], cost_ok=ok[1], halves_ok=ok[2], beats_random=ok[3], PASS=all(ok))

def judge():
    d = pd.read_parquet(OUT); d[KEY] = d[KEY].fillna(''); old = d[d.exit_date < SPLIT]; s = table(old, ['sym', *KEY]); s = s[s.trades >= 60].reset_index(); J = []
    for (st, sym), g in s.groupby(['strategy', 'sym']):
        k = tuple(g.loc[g.t.idxmax(), KEY]); J.append((st, sym, k, d[(d[KEY] == list(k)).all(axis=1) & (d.sym == sym)]))
    with ProcessPoolExecutor(8) as ex: P = pd.DataFrame(ex.map(judge_one, J))
    P.to_csv('reports/manual4_picks.csv', index=False)
    W = []          # walk-forward: every two years choose again on all earlier data, then trade the choice for two years
    for (st, sym), g in d.groupby(['strategy', 'sym']):
        for y in range(2013, 2027, 2):
            z = table(g[g.exit_date < T(f'{y}-01-01')], KEY); z = z[z.trades >= 60]
            if len(z): k = z.t.idxmax(); n = g[(g.entry_date >= T(f'{y}-01-01')) & (g.entry_date < T(f'{y+2}-01-01'))]; W.append(n[(n[KEY] == list(k)).all(axis=1)])
    W = pd.concat(W); F = pd.DataFrame([dict(strategy=st, sym=sym) | measure(g) for (st, sym), g in list(W.groupby(['strategy', 'sym'])) + [((st, 'ALL 4'), g) for st, g in W.groupby('strategy')]]); F.to_csv('reports/manual4_walkforward.csv', index=False); W.to_parquet('data/cache/manual4_walk.parquet')
    return P, F

if __name__ == '__main__':
    pd.set_option('display.width', 260, 'display.max_columns', 50, 'display.max_rows', 200); a = sys.argv[1]
    if a == 'run':
        d = collect(SYMS); d.to_parquet(OUT); d['period'] = np.where(d.entry_date < SPLIT, '2005-2016', '2017-2026'); s = table(d, ['period', 'sym', *KEY]).reset_index(); s.round(3).to_csv('reports/manual4_all.csv', index=False); print(len(d), 'trades,', d.groupby(KEY).ngroups, 'configurations')
        print(s[s.trades >= 30].groupby(['strategy', 'sym', 'period']).agg(configs=('avgR', 'size'), median_avgR=('avgR', 'median'), median_free=('avgR_free', 'median'), share_positive=('avgR', lambda x: 100*(x > 0).mean())).round(3).to_string())
    elif a == 'judge':
        P, F = judge(); print(P.round(2).to_string(index=False)); print(F.round(2).to_string(index=False))
    elif a == 'unseen':
        P = pd.read_csv('reports/manual4_picks.csv').fillna({c: '' for c in KEY}); keys = {tuple(x) for x in P[KEY].to_numpy()}; d = collect(NEW, keys); R = []
        for x in P.itertuples(): k = [getattr(x, c) for c in KEY]; t = d[(d[KEY] == k).all(axis=1)]; R.append(dict(strategy=x.strategy, picked_on=x.sym, PASS=x.PASS, markets_up=int((t.groupby('sym').R.mean() > 0).sum())) | measure(t))
        R = pd.DataFrame(R); R.round(3).to_csv('reports/manual4_unseen.csv', index=False); print(R.round(2).to_string(index=False))
