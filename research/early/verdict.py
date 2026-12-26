"""One table for every setup on every FTMO market: does it make money after costs? Usage: python research/early/verdict.py  (writes reports/verdict.csv)
Keep rule, fixed before looking: the account grows at normal costs AND average R is above 0 in both halves of the history."""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import stocks17y
from backtest import load
from falcon.engine import run, signals, stats
T = pd.Timestamp; END = '2026-12-18'; SPLIT = {'stock': ('2011-01-03', '2018-12-31'), 'metal': ('2006-01-01', '2016-06-30'), 'index': ('2006-01-01', '2016-06-30'), 'crypto': ('2018-01-01', '2022-06-30')}
B = None
def job(a):
    global B
    if B is None: b, _ = stocks17y.books('ftmo'); B = {**b, **{k: v for k, v in load().items() if v.cls != 'stock'}}
    st, cls = a; b = {k: v for k, v in B.items() if v.cls == cls}; s = signals(b, {cls: (st,)}); start, mid = SPLIT[cls]; big = dict(max_open=999, risk=1e-5)
    c, t = run(b, s, T(start), T(END), **big)
    if len(t) < 5: return dict(setup=st, market=cls, trades=len(t))
    lo, hi = stocks17y.ci(t); e = t[t.entry_date <= mid]; l = t[t.entry_date > mid]; c1, t1 = run(b, s, T(start), T(END)); c2, _ = run(b, s, T(start), T(END), mult=2); q = stats(c1, t1)
    o = dict(setup=st, market=cls, trades=len(t), win=round(100*(t.R > 0).mean()), avgR=t.R.mean(), lo90=lo, hi90=hi, half1=e.R.mean(), half2=l.R.mean(), n1=len(e), n2=len(l), pct_yr=q['pct_yr'], maxdd=q['maxdd'], pct_yr_2x=stats(c2, t1)['pct_yr'],
             avgR_without_top5=t.R.sort_values()[:-5].mean())
    if st == 'trend':
        o['random_avgR'] = np.mean([run(b, signals(b, {cls: ('random',)}, np.random.default_rng(i)), T(start), T(END), **big)[1].R.mean() for i in range(10)])
    o['profitable'] = bool(q['pct_yr'] > 0 and e.R.mean() > 0 and l.R.mean() > 0); return o
if __name__ == '__main__':
    J = [(s, m) for m in SPLIT for s in stocks17y.SETUPS if not (s == 'rsi2dip' and m != 'stock')]
    with ProcessPoolExecutor(4) as ex: d = pd.DataFrame(ex.map(job, J)).round(3)
    d['risk_pct'] = np.where(d.market == 'crypto', .5, 1.)          # the engine halves risk on crypto
    team = {('trend', 'metal'): 'keep', ('trend', 'crypto'): 'keep, weak', ('rsi2dip', 'stock'): 'keep, weak', ('v_pullback', 'metal'): 'weak, not scanned'}
    d['team'] = [team.get(k, 'discard') for k in zip(d.setup, d.market)]      # review of 2026-12-20, not computed
    d.to_csv('reports/verdict.csv', index=False); pd.set_option('display.width', 260); print(d.to_string(index=False))
