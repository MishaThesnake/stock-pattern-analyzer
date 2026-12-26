"""Build-period search (data cut before 2019-01-01 in lib.load). Every configuration run is appended to configs.csv, up to 60.
Usage: python research/tudor-jones/build.py <round>"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from lib import *
FROM, TO, MID = '2006-01-01', '2018-12-31', '2012-07-01'

def breakout(N, filt=250):
    """Close beyond the previous N-day high (long) or low (short), on the side of the `filt`-day price change. Score: 100-day move in ATRs."""
    def f(m):
        c, h, l = (pd.Series(x) for x in (m.c, m.h, m.l)); up, dn = c > h.shift().rolling(N).max(), c < l.shift().rolling(N).min()
        if filt: q = c - c.shift(filt); up &= q > 0; dn &= q < 0
        return (up.astype(int) - dn.astype(int)).to_numpy(), ((c - c.shift(100)).abs()/m.atr).to_numpy()
    return f

def agree(Ls):
    """Price change over every length in Ls has the same sign, and did not the day before."""
    def f(m):
        c = pd.Series(m.c); q = sum(np.sign(c - c.shift(n)) for n in Ls)/len(Ls); s = q.where(q.abs() == 1, 0.); s = s.where(s != s.shift(), 0.); s[c.shift(max(Ls)).isna()] = 0
        return s.to_numpy(), ((c - c.shift(100)).abs()/m.atr).to_numpy()
    return f

def revert(kind, filt, thr=2.5):
    """Short-term stretch, traded back toward the 5-day mean: buy weakness, sell strength. With `filt`, only on the side of the `filt`-day average."""
    def f(m):
        c, h, l = (pd.Series(x) for x in (m.c, m.h, m.l)); ma = c.rolling(5).mean(); z = (c - ma)/m.atr
        if kind == 'rsi': d = c.diff(); u, w = d.clip(lower=0).ewm(alpha=.5, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); x = 100 - 100/(1 + u/w.replace(0, 1e-12)); up, dn = x < 5, x > 95
        elif kind == 'move': x = (c - c.shift(5))/m.atr; up, dn = x < -thr, x > thr
        else: x = (c - l)/(h - l).replace(0, np.nan); up, dn = (x < .1) & (c < l.shift()), (x > .9) & (c > h.shift())
        up &= c < ma; dn &= c > ma
        if filt: a = c.rolling(filt).mean(); up &= c > a; dn &= c < a
        return (up.astype(int) - dn.astype(int)).to_numpy(), z.abs().to_numpy()
    return f

_X = {}
def fx_rank(W, L, gate, N):
    """Currency strength = mean L-day return against the other majors. Trade only pairs of a top-`gate` against a bottom-`gate` currency, on an N-day breakout in that direction."""
    if L not in _X:
        P = pd.DataFrame({s: np.log(m.d.close) for s, m in W.items() if m.group == 'fx'}).ffill(limit=5); D = P - P.shift(L); cur = sorted({x for s in D for x in (s[:3], s[4:])})
        _X[L] = pd.DataFrame({u: pd.concat([D[s] if s[:3] == u else -D[s] for s in D if u in (s[:3], s[4:])], axis=1).mean(axis=1) for u in cur}).rank(axis=1)
    K = _X[L]; n = K.shape[1]
    def f(m):
        if m.group != 'fx': return np.zeros(len(m.c)), np.zeros(len(m.c))
        a, b = (K[u].reindex(m.idx).to_numpy() for u in (m.name[:3], m.name[4:])); s, _ = breakout(N, 0)(m); ok = ((a > n - gate) & (b <= gate) & (s > 0)) | ((b > n - gate) & (a <= gate) & (s < 0)); return np.where(ok, s, 0), np.abs(a - b)
    return f

def rounds(r):
    base = dict(k=3, how='trail', cap=.2, per_leg=2)
    if r == 1: return [(f'breakout {N}d, 250d filter', ('b', N, 250), {**base, 'k': k}) for N in (20, 50, 100, 200) for k in (2, 3, 4, 5)]
    if r == 2: return [(f'breakout {N}d, no filter', ('b', N, 0), {**base, 'k': k}) for N in (50, 100) for k in (3, 5)] + [(f'breakout {N}d, 250d filter', ('b', N, 250), {**base, 'k': k, 'how': f'chan{q}'}) for N, q, k in ((50, 25, 3), (100, 50, 3), (50, 25, 5), (100, 50, 5))] + \
        [(f'all of {L} days agree', ('a', L), {**base, 'k': k}) for L in ((20, 60, 250), (60, 120, 250)) for k in (3, 5)] + [(f'currency rank {L}d top/bottom {g}, {N}d breakout', ('x', L, g, N), {**base, 'k': k}) for L, g, N, k in ((60, 3, 20, 3), (60, 3, 20, 5), (250, 3, 20, 3), (250, 3, 20, 5))]
    if r == 3: return [(f'reversal {n}, {"200d side" if f else "no filter"}', ('r', n, f), {**base, 'k': k, 'how': 'ma5', 'maxb': 10, 'hold': 5}) for n in ('rsi', 'move', 'bar') for f in (200, 0) for k in (3, 5)] + \
        [(f'breakout {N}d, 250d filter', ('b', N, 250), {**base, **q}) for N in (100, 200) for q in (dict(cap=.1), dict(per_leg=1))]
    if r == 4:
        rv = {**base, 'how': 'ma5', 'maxb': 10, 'hold': 5}; nm = 'reversal move'          # selection rule fixed before this round: highest avgR with per_week >= 2.0 and min_year >= 60
        return [(f'{nm} entry, 200d side, trend exit', ('r', 'move', 200), {**base, 'k': k}) for k in (3, 5)] + [(f'{nm}, 200d side', ('r', 'move', 200), {**rv, 'k': k, 'per_leg': 1}) for k in (3, 5)] + \
            [(f'{nm} {x} ATR, 200d side', ('r', 'move', 200, x), {**rv, 'k': 5}) for x in (2., 3.)] + [(f'{nm}, {f}d side', ('r', 'move', f), {**rv, 'k': 5}) for f in (100, 250)] + [(f'{nm}, 200d side', ('r', 'move', 200), {**rv, 'k': 5, 'how': 'ma10', 'maxb': 20, 'hold': 10})] + \
            [(f'breakout {N}d, 250d filter', ('b', N, 250), {**base, 'per_leg': 1}) for N in (20, 50)] + [('all of (20, 60, 250) days agree', ('a', (20, 60, 250)), {**base, 'per_leg': 1})]
    return []

def run(a):
    name, sg, kw = a; W = _W[0]; sig = breakout(*sg[1:]) if sg[0] == 'b' else agree(sg[1]) if sg[0] == 'a' else revert(*sg[1:]) if sg[0] == 'r' else fx_rank(W, *sg[1:])
    t = portfolio(W, sig, frm=FROM, to=TO, **kw); s = stats(t, FROM, TO, MID); b = baseline(W, t, kw['k'], kw['how'], kw.get('maxb', 250), seeds=10, frm=FROM, to=TO); g = t.groupby('group').R.agg(['mean', 'size'])
    return dict(config=name, **kw, **s, random=b.mean(), **{f'R_{x}': g['mean'].get(x) for x in ('fx', 'exotic', 'index', 'precious', 'copper', 'energy', 'crops')}, **{f'n_{x}': g['size'].get(x) for x in ('fx', 'exotic', 'index', 'precious', 'copper', 'energy', 'crops')})
_W = []
def init(): _W.append(load())

if __name__ == '__main__':
    r = int(sys.argv[1]); J = rounds(r); F = HERE/'configs.csv'; old = pd.read_csv(F) if F.exists() else None
    if old is not None and (old['round'] == r).any(): sys.exit('round already run')
    assert len(J) + (0 if old is None else len(old)) <= 60
    with ProcessPoolExecutor(3, initializer=init) as ex: R = pd.DataFrame(list(ex.map(run, J)))
    R.insert(0, 'round', r); pd.concat([old, R]).round(4).to_csv(F, index=False); pd.set_option('display.width', 300); pd.set_option('display.max_columns', 50); print(R.round(3).drop(columns=['round']).to_string(index=False))
