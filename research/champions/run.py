"""python research/champions/run.py   every rule and configuration on the US market -> data/cache/champ_*.parquet, reports/champions_*.csv"""
import sys; sys.path[:0] = ['.', 'research/lab', 'research/champions']
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import rules as X, judge as J, stats as S
SLOTS, NEWDAY = 10, 5          # at most 10 open trades and 5 new ones a day, strongest 3-month move first
MK = RS = None
def init(a, b): global MK, RS; MK, RS = a, b

def market(d):
    """Market line and strength ranks, from liquid stocks only, using that day's closes."""
    C = d.pivot(index='date', columns='ticker', values='close').astype('float32'); V = d.assign(x=d.close*d.volume).pivot(index='date', columns='ticker', values='x').rolling(20).mean(); ret = C.pct_change(fill_method=None).clip(-.5, .5).where(V.shift() >= 50e6); line = (1 + ret.mean(axis=1).fillna(0)).cumprod(); g = lambda n: C/C.shift(n) - 1; s = (.4*g(63) + .2*(g(126) + g(189) + g(252))).where(V >= 5e6); return line, s.rank(axis=1, pct=True).astype('float32')

def job(a):
    """One batch of stocks. what: 'rules' -> trades of every configuration; 'pool' -> random-entry twins for the BASE rules."""
    batch, what, widths = a; out = []
    for t, d in batch:
        d = d.set_index('date'); d = d[~d.index.duplicated()]
        if len(d) < 300: continue
        m = MK.reindex(d.index).eq(True); rs = RS[t].reindex(d.index) if t in RS else pd.Series(np.nan, d.index); F = {False: X.prep(d, False), True: X.prep(d, True)}; rng = np.random.default_rng(len(d))
        if F[False]['dv'].max() < 20e6: continue
        for name in X.GRIDS:
            f = F[name == 'SHORT']
            for cfg, k in X.orders(name, f, m, rs):
                if what == 'rules':
                    q = X.trade(f, cfg, k)
                    if q is not None: out.append(q.assign(rule=name, sym=t))
                    if name == 'LUK' and cfg == (9, 9, 1):
                        q = X.trade(f, cfg, k, kind=2)
                        if q is not None: out.append(q.assign(rule='LUK at the close', sym=t))
                else:
                    q = X.pool_trades(f, k, X.screen(name, f, m, rs), widths[name], rng)
                    if q is not None: out.append(q[['entry_date', 'exit_date', 'R']].assign(rule=name, sym=t))
                    break
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()

def portfolio(t):
    """Trades one account could take: SLOTS open at once, NEWDAY new a day, one per stock, strongest first."""
    t = t.sort_values(['entry_date', 'rank'], ascending=[True, False]); keep = np.zeros(len(t), bool); op = []; E, Z, Y = t.entry_date.to_numpy(), t.exit_date.to_numpy(), t.sym.to_numpy(); day = None; new = 0
    for i in range(len(t)):
        if E[i] != day: day, new = E[i], 0; op = [o for o in op if o[0] >= day]
        if len(op) < SLOTS and new < NEWDAY and all(o[1] != Y[i] for o in op): keep[i] = True; op.append((Z[i], Y[i])); new += 1
    return t[keep]

def random_one(a):
    """One random-entry account: random eligible stocks on random eligible days, the same slot limits as the rule, then the rule's own number of trades in each month."""
    q, want, seed = a; r = np.random.default_rng(seed); q = q.assign(rank=r.random(len(q))).sort_values(['entry_date', 'rank'], ascending=[True, False]); q = q[q.groupby('entry_date').cumcount() < 3*NEWDAY]; q = portfolio(q); out = []
    for m, g in q.groupby(q.entry_date.dt.to_period('M')):
        if m in want: out.append(g.R.to_numpy()[r.permutation(len(g))[:want[m]]])
    return np.concatenate(out).mean()

def random_sets(b, pool, ex, n=300):
    want = b.groupby(b.entry_date.dt.to_period('M')).size().to_dict(); pool = pool[pool.entry_date.dt.to_period('M').isin(want)]; return np.array(list(ex.map(random_one, [(pool, want, s) for s in range(n)], chunksize=4)))

def judge_rule(a): return a[0], J.judge(a[1], a[2], *a[3:5], seed=1)

def collect(d, what, widths=None):
    line, rs = market(d); on = X.ema(line, 9) > X.ema(line, 21); B = [(t, g[['date', 'open', 'high', 'low', 'close', 'volume']]) for t, g in d.groupby('ticker')]; n = 60
    with ProcessPoolExecutor(7, initializer=init, initargs=(on, rs)) as ex: return pd.concat(ex.map(job, [(B[i::n], what, widths) for i in range(n)]), ignore_index=True)

if __name__ == '__main__':
    pd.set_option('display.width', 260, 'display.max_columns', 60, 'display.max_rows', 200); d = pd.read_parquet('data/cache/us_all.parquet')
    if 'again' in sys.argv: t = pd.read_parquet('data/cache/champ_all.parquet')          # keep the rule trades, redo the rest
    else: t = collect(d, 'rules'); t['cfg'] = t.cfg.astype('category'); t.to_parquet('data/cache/champ_all.parquet')
    print('trades', len(t), t.groupby('rule').size().to_dict())
    P = pd.concat([portfolio(g).assign(rule=r) for (r, c), g in t.groupby(['rule', 'cfg'], observed=True)]); P['cfg'] = P.cfg.astype(str); P.to_parquet('data/cache/champ_portfolio.parquet'); t['cfg'] = t.cfg.astype(str)
    W = {r: P[(P.rule == r) & (P.cfg == X.NAMES[r][0])].width.to_numpy() for r in X.GRIDS}; pool = collect(d, 'pool', W); pool['sym'] = pool.sym.astype('category').cat.codes; pool.to_parquet('data/cache/champ_pool.parquet'); st, en = pd.Timestamp('2005-06-01'), d.date.max(); rows = []
    with ProcessPoolExecutor(7) as ex: R = dict(ex.map(judge_rule, [(r, P[P.rule == r], X.NAMES[r], st, en) for r in X.GRIDS]))
    ex = ProcessPoolExecutor(7)
    for r, j in R.items():
        b = P[(P.rule == r) & (P.cfg == X.NAMES[r][0])]; a = t[(t.rule == r) & (t.cfg == X.NAMES[r][0])]; g = pool[pool.rule == r].drop(columns='rule'); g = g.sample(min(len(g), 400000), random_state=0); N = random_sets(b, g, ex); p = (N >= b.R.mean()).mean(); E = lambda x, y: b[b.entry_date.dt.year.between(x, y)].R.mean(); m = J.marks(j, p); rows.append(dict(rule=r) | j | dict(all_signals=len(a), all_signals_avgR=a.R.mean(), random_avgR=N.mean(), null_p=p, avg_pct=b.pct.mean(), y2005_12=E(2005, 2012), y2013_19=E(2013, 2019), y2020_26=E(2020, 2026), marks_passed=sum(m.values())) | m)
    R = pd.DataFrame(rows).set_index('rule'); R.to_csv('reports/champions_summary.csv'); print(R.T.to_string())
    q = t[(t.rule == 'LUK at the close') & (t.sig_date >= '2016-01-04')]; print('\nLUK at the close, 2016 to Mar 2026, all signals (published study on CRSP, dead stocks included, to Aug 2026: 287 trades, 29% wins, +2.10% a trade, +14.3/-2.9)'); print(len(q), 'trades', round(100*(q.pct > 0).mean(), 1), '% wins', round(q.pct.mean(), 2), '% a trade before costs; win', round(q.pct[q.pct > 0].mean(), 1), 'loss', round(q.pct[q.pct <= 0].mean(), 1)); print(q.groupby(q.sig_date.dt.year).pct.agg(['size', 'mean']).round(2).T.to_string())
    Y = P[[c in {X.NAMES[r][0] for r in X.GRIDS} and c == X.NAMES.get(r, [''])[0] for r, c in zip(P.rule, P.cfg)]]; Z = Y.groupby(['rule', Y.entry_date.dt.year]).R.mean().unstack(0).round(2); Z.to_csv('reports/champions_years.csv'); print(Z.to_string())
