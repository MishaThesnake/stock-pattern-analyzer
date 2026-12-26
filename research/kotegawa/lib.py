"""Kotegawa desk: crypto engine. Signals use completed daily bars, fills at the next open, stop before exit in the same bar.
Every position has a hard stop of k x ATR20 known at the signal close. A coin whose data ends (delisted) is closed at its last close."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); import os; os.chdir(ROOT)
import numpy as np, pandas as pd
T = pd.Timestamp; HOLD = T('2022-07-01'); END = T('2026-12-18'); START = T('2018-01-01')
SIDE = (.10/2 + .065)/100; NIGHT = 30/100/365                 # half spread + commission per side; swap per night, long AND short

def load(until):
    import pit_crypto as P
    old, w = P.world(); w = {s: d[:until] for s, d in w.items()}; return list(old), {s: d for s, d in w.items() if len(d) > 30}

class Panel:
    """Aligned day x coin frames, computed once. Nothing here looks past its own row."""
    def __init__(p, w, n=30, vdays=20):
        f = lambda k: pd.DataFrame({s: d[k] for s, d in w.items()}).asfreq('D')
        p.w = w; p.o, p.h, p.l, p.c, p.v = (f(k) for k in ('open', 'high', 'low', 'close', 'volume')); p.days = p.c.index; p.syms = list(p.c.columns)
        p.dv = p.c*p.v; p.member = p.dv.rolling(vdays, min_periods=vdays).mean().rank(axis=1, ascending=False).le(n)
        pc = p.c.shift(); tr = np.fmax(np.fmax((p.h - p.l).to_numpy(), (p.h - pc).abs().to_numpy()), (p.l - pc).abs().to_numpy()); p.atr = pd.DataFrame(tr, p.days, p.syms).rolling(20).mean()
        p.btc = p.c['BTCUSD']; p.O, p.H, p.L, p.C, p.A = (x.to_numpy() for x in (p.o, p.h, p.l, p.c, p.atr)); p.last = {s: p.days.get_loc(d.index[-1]) for s, d in w.items()}
    def ma(p, n): return p.c.rolling(n).mean()
    def up(p, n): return p.btc > p.btc.rolling(n).mean()
    def rel(p, n): r = p.c/p.c.shift(n); return r.div(r['BTCUSD'], axis=0)

def sim(p, i, j, side, k, leave, maxb=60):
    """Signal on row i, coin column j. Returns (entry row, exit row, entry, stop, exit, R, cost) or None. `leave` is a numpy day x coin array."""
    z = p.last[p.syms[j]]; e0 = i + 1
    if e0 > z or not p.A[i, j] > 0 or not p.O[e0, j] > 0: return None
    e = p.O[e0, j]; r = k*p.A[i, j]; s = e - side*r
    if s <= 0: return None
    q = None
    for t in range(e0, z + 1):
        o = p.O[t, j]
        if not o > 0: continue                                       # a missing day: cannot trade
        if t > e0 and (done or t - e0 >= maxb): q, px = t, o; break
        if (p.L[t, j] <= s) if side > 0 else (p.H[t, j] >= s): q, px = t, (s if t == e0 else (min(o, s) if side > 0 else max(o, s))); break
        done = bool(leave[t, j])
    if q is None: q, px = z, p.C[z, j]
    cost = (e + px)*SIDE + (e + px)/2*NIGHT*(q - e0); return e0, q, e, s, px, (side*(px - e) - cost)/r, cost/r

def pick(p, books, a, b, week=3, day=1, slots=99):
    """books: list of (entry frame, score frame, side, k, leave array, maxb). Each day the best-ranked new signals are taken:
    at most `day` a day, `week` a calendar week (by entry date), `slots` open at once, one position per coin."""
    sig = {}
    for n, (en, sc, side, k, leave, mb) in enumerate(books):
        m = (en & p.member).to_numpy(bool); S = sc.to_numpy(float)
        for i, j in zip(*np.nonzero(m)): sig.setdefault(i, []).append((-S[i, j] if S[i, j] == S[i, j] else 9e9, j, n))
    out, busy, cnt = [], {}, {}
    for i in sorted(sig):
        if i + 1 >= len(p.days): break
        d = p.days[i + 1]
        if d < a or d > b: continue
        wk = d - pd.Timedelta(days=d.dayofweek); left = min(day, week - cnt.get(wk, 0), slots - sum(x > i + 1 for x in busy.values()))
        for sc, j, n in sorted(sig[i]):
            if left <= 0: break
            if busy.get(j, -1) > i: continue
            x = sim(p, i, j, books[n][2], books[n][3], books[n][4], books[n][5])
            if x is None: continue
            busy[j] = x[1]; left -= 1; cnt[wk] = cnt.get(wk, 0) + 1; out.append((p.syms[j], books[n][2], p.days[x[0]], p.days[x[1]], *x[2:]))
    return pd.DataFrame(out, columns=['sym', 'side', 'entry_date', 'exit_date', 'entry', 'stop', 'exit', 'R', 'cost'])

def ci(t, n=2000):
    from stocks17y import ci as f
    return f(t, n)

def rand(p, t, books, pools, seeds=20):
    """Random entries: the same number of trades per side as `t`, on random member coin-days in `pools[side]`, same stop size and exit, one position per coin."""
    res = []
    B = {b[2]: b for b in books}; a, b = t.entry_date.min(), t.entry_date.max(); ok = (p.days >= a - pd.Timedelta(days=1)) & (p.days < b)
    for s in range(seeds):
        g = np.random.default_rng(s); R = []
        for side, q in t.groupby('side'):
            m = (pools[side] & p.member).to_numpy(bool) & ok[:, None]; ii, jj = np.nonzero(m); busy = {}; pk = np.sort(g.choice(len(ii), min(len(ii), 2*len(q)), replace=False)); n = []
            for z in pk:
                i, j = ii[z], jj[z]
                if busy.get(j, -1) > i: continue
                x = sim(p, i, j, side, B[side][3], B[side][4], B[side][5])
                if x: busy[j] = x[1]; n.append(x[5])
            n = np.array(n); R += list(g.choice(n, min(len(n), len(q)), replace=False))
        res.append(np.mean(R))
    return np.array(res)

def stats(t, a, b, mid=None):
    mid = mid or a + (b - a)/2; yrs = (b - a).days/365.25; lo, hi = ci(t); ev = pd.concat([pd.Series(1, t.entry_date), pd.Series(-1, t.exit_date)]).groupby(level=0).sum().sort_index().cumsum()
    y = t.entry_date.dt.year.value_counts().sort_index()
    return dict(trades=len(t), per_week=round(len(t)/yrs/52.18, 2), min_year=int(y.min()), win=round(100*(t.R > 0).mean(), 1), avgR=round(t.R.mean(), 3), lo90=lo, hi90=hi, avgR_2x=round((t.R - t.cost).mean(), 3),
                half1=round(t[t.entry_date <= mid].R.mean(), 3), half2=round(t[t.entry_date > mid].R.mean(), 3), no_top5=round(t.R.sort_values()[:-5].mean(), 3), max_open=int(ev.max()), days_held=round((t.exit_date - t.entry_date).dt.days.mean(), 1),
                longs=int((t.side > 0).sum()), avgR_long=round(t[t.side > 0].R.mean(), 3), avgR_short=round(t[t.side < 0].R.mean(), 3), by_year=' '.join(f'{k}:{len(g)}/{g.R.mean():+.2f}' for k, g in t.groupby(t.entry_date.dt.year)))
