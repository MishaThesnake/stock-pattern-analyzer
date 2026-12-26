"""After the independent review: random entries drawn only from days when the rule's own trend conditions hold (the first twin used any day). Same market, count, stop sizes, exits and 8 places. -> reports/validation/fair_twin.csv"""
import pickle, zlib
from concurrent.futures import ProcessPoolExecutor
import run_ab as RA
from run_ab import *
def cond(st, d, cls):
    c = d.close
    if st == 'A1': return (c > d.m50) & (d.m50 > d.m200) & (d.rs >= .8)
    if st == 'A2':
        lo, hi = d.low.rolling(252).min(), d.high.rolling(252).max(); t = (c > d.m50) & (d.m50 > d.m150) & (d.m150 > d.m200) & (d.m200 > d.m200.shift(22)) & (c >= .75*hi) & lo.notna()
        if cls in ('stock', 'crypto'): t &= c >= 1.3*lo
        return t & (d.rs >= .7) if cls == 'stock' else t
    if st == 'A3': return d.m200.notna() if cls != 'crypto' else c > 0
    e = c.ewm(span=20, adjust=False).mean(); return (c > d.m50) & (e > e.shift(5)) & (c > e) if st == 'B1' else c > d.m50          # B1's trend part, without the dip and the green candle
def job(a):
    st, cls = a; q = pickle.load(open(OUT/f'AB_{st}_{cls}.pkl', 'rb')); base = account(q['base'], 8); W, l, c = world(cls); F = {}
    for s, d in W.items(): d = d.copy(); d['elig'] = d.elig & cond(st, d, cls).fillna(False); F[s] = d
    WORLD[cls, False] = (F, l, c); tw = twins(st, cls, q['base'], 500); r = base.R.mean(); return dict(id=st, cls=cls, trades=len(base), R=r, old_twin=q['twins'].mean(), old_p=100*(q['twins'] >= r).mean(), fair_twin=tw.mean(), fair_p=100*(tw >= r).mean())
if __name__ == '__main__':
    J = [('A1', 'stock'), ('A2', 'metal'), ('B1', 'metal'), ('A2', 'stock'), ('A2', 'crypto'), ('A3', 'index'), ('B6', 'crypto'), ('B6', 'stock')]
    with ProcessPoolExecutor(8) as ex: D = pd.DataFrame(ex.map(job, J))
    D.round(4).to_csv('reports/validation/fair_twin.csv', index=False); print(D.round(3).to_string())
