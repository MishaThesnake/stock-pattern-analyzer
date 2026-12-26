"""The seven champion rules of research/lab/PROTOCOL.md on daily stock bars. Run with the lab environment (numba). No look-ahead: a signal uses bars up to t, orders are for t+1."""
import sys; sys.path[:0] = ['.', 'research/lab', 'research/champions']
from itertools import product
import numpy as np, pandas as pd
from numba import njit
ema = lambda x, n: x.ewm(span=n, adjust=False).mean()
sma = lambda x, n: x.rolling(n).mean()
SIDE, SWAP = .07, .0220          # % per side; % per night (median FTMO share swap, long; short is .0174)
GRIDS = dict(LUK=((9, 5, 13, 21), (9, 21), (1, 0)), LAW=((.25, .15), (1, 0), (1, 0), ('band', 'ema10')), KULL=((10, 20), (10, 20), (1., .5), (.05, .04)), PIVOT=((.10, .15), (1, 0), ('low', 'adr'), (20, 10)), VCP=((.6, .45), (.08, .05), (50, 20), (.8, .9)), KELL=((5, 10), (20, 10), (1, 0), (.03, .05)), SHORT=((21, 9), (9, 21), (1, 0), (.04, .06)))
NAMES = {k: ['|'.join(map(str, c)) for c in product(*g)] for k, g in GRIDS.items()}

@njit(cache=True)
def sim(o, h, l, c, sig, kind, life, trig, stop, lo_r, hi_r, trail, part_r, part_pct, part_d, part_f, ext, be, hold):
    """kind 0 next open, 1 buy-stop, 2 this close. Prices are mirrored (negative) for shorts. A close under `trail` exits at the next open. Returns signal, entry, exit, e, s, average exit price, part-exit bar."""
    out = []; n = len(c); t = 0
    while t < n - 1:
        if not sig[t]: t += 1; continue
        s = stop[t]; j = -1; e = 0.
        if kind == 2: j = t; e = c[t]
        elif kind == 0: j = t + 1; e = o[j]
        else:
            for q in range(t + 1, min(n, t + 1 + life)):
                if h[q] >= trig[t]: j = q; e = max(o[q], trig[t]); break
        if j < 0: t += 1; continue
        r = e - s; w = r/abs(e)
        if not (w >= lo_r[t] and w <= hi_r[t]): t += 1; continue
        cur = s; left = 1.; got = 0.; k = j + 1 if kind == 2 else j; pj = -1; px = np.nan; tp = e + part_r*r if part_r > 0 else e + part_pct*abs(e) if part_pct > 0 else np.inf; leave = False
        while k < n:
            if leave or k - j >= hold: px = o[k]; break
            if l[k] <= cur: px = min(o[k], cur) if k > j else cur; break
            if pj < 0 and h[k] >= tp and k > j: got = part_f*max(o[k], tp); left = 1 - part_f; pj = k
            if pj < 0 and ((part_d > 0 and k - j >= part_d) or c[k] >= ext[k]): got = part_f*c[k]; left = 1 - part_f; pj = k
            if be and pj == k: cur = max(cur, e) if c[k] > e else cur
            if c[k] < trail[k]: leave = True
            k += 1
        if np.isnan(px): break
        out.append((t, j, k, e, s, got + left*px, pj)); t = max(k - 1, t + 1) if leave else max(k, t + 1)
    return out

def prep(d, short):
    """Facts for one stock. d has open, high, low, close, volume by date. Shorts see mirrored prices; % facts are worked out on real prices."""
    o, h, l, c, v = (d[k].astype(float) for k in ('open', 'high', 'low', 'close', 'volume')); f = dict(adr=(h/l - 1).rolling(20).mean(), dv=(c*v).rolling(20).mean(), dollars=c*v, v=v, v50=sma(v, 50), up21=c/c.shift(21) - 1, up63=c/c.shift(63) - 1, up126=c/c.shift(126) - 1)
    if short: o, h, l, c = -o, -l, -h, -c
    f |= dict(o=o, h=h, l=l, c=c, d=d); return f

def avwap(f):
    """Volume-weighted average price since the day of the 250-day high."""
    d = f['d']; tp = ((d.high + d.low + d.close)/3).to_numpy(float); v = d.volume.to_numpy(float); cv, cp = np.r_[0, np.cumsum(v)], np.r_[0, np.cumsum(v*tp)]; H = d.high.to_numpy(float); n = len(H); a = np.full(n, np.nan)
    if n < 60: return pd.Series(a, d.index)
    w = pd.Series(H).rolling(250, min_periods=60).apply(lambda x: len(x) - 1 - np.argmax(x), raw=True).to_numpy(); t = np.flatnonzero(np.isfinite(w)); i = (t - w[t]).astype(int); q = cv[t+1] - cv[i]; a[t] = np.where(q > 0, (cp[t+1] - cp[i])/np.where(q > 0, q, 1), np.nan); return pd.Series(a, d.index)

def orders(name, f, mkt, rs):
    """Yields (config, arguments for sim). mkt: True when the market line is on. rs: strength rank 0-1."""
    o, h, l, c, adr, dv = (f[k] for k in ('o', 'h', 'l', 'c', 'adr', 'dv')); n = len(c); inf = np.full(n, np.inf); E = {k: ema(c, k) for k in (5, 9, 10, 13, 20, 21, 50)}; M = {k: sma(c, k) for k in (10, 20, 50, 150, 200)}; P = lambda **k: dict(dict(kind=0, life=1, trig=inf, lo_r=.02, hi_r=.08, part_r=0., part_pct=0., part_d=0, part_f=0., ext=inf, be=False, hold=10**6), **k); rng = (h - l).replace(0, np.nan); old = pd.Series(np.arange(n) >= 260, c.index); y = lambda x: x.shift()
    if name == 'LUK':
        av = avwap(f); base = (dv >= 50e6) & (adr >= .05) & ((f['up21'] >= .3) | (f['up63'] >= .3)) & (E[9] > E[21]) & (E[21] > E[50]); bar = (c > o) & ((c - l)/rng >= .4) & mkt & old
        for p, x, a in product(*GRIDS[name]): s = y(E[p]); g = y(base).eq(True) & bar & (l <= s) & (l >= s*(1 - y(adr))) & (c > s) & ((a == 0) | y(c > av).eq(True)); w = (c - l)/c; g &= (w >= .02) & (w <= np.minimum(.05, y(adr)/2)); yield (p, x, a), P(sig=g, stop=l, lo_r=.01, hi_r=.08, trail=E[x], part_r=3., part_f=.15, hold=15)
    if name == 'LAW':
        hi60 = h.rolling(60).max(); lo_b, up_b = np.minimum(E[20], M[20]), np.maximum(E[20], M[20]); new = h >= hi60; old_hi = y(h).rolling(60).max().shift(20); heavy = (f['v'] >= 1.5*f['v50']).rolling(20).max() > 0; q = np.arange(n)
        for m, vc, oh, x in product(*GRIDS[name]):
            imp = new & (c/l.rolling(20).min() - 1 >= m) & heavy; i = pd.Series(np.where(imp, q, np.nan), c.index).ffill(limit=15); age = pd.Series(q, c.index) - i; touch = l <= up_b; seen = touch.cumsum(); ii = i.fillna(0).astype(int).to_numpy(); first = touch & (y(seen) == seen.to_numpy()[ii]); cv = f['v'].cumsum(); mv = (cv - cv.to_numpy()[ii])/age.where(age > 0); ref = old_hi.to_numpy()[ii]
            g = (dv >= 100e6) & (age >= 2) & first & (c >= lo_b*.98) & old & ((vc == 0) | (mv < f['v50'])) & ((oh == 0) | ((l/ref - 1).abs() <= .05)); st = np.minimum(l, lo_b) - .1*adr*c; yield (m, vc, oh, x), P(sig=g, kind=1, life=3, trig=h, stop=st, trail=lo_b*.99 if x == 'band' else E[10], part_r=5., part_f=1/3)
    if name == 'KULL':
        mom = (f['up21'] >= .25) | (f['up63'] >= .5) | (f['up126'] >= 1.5)
        for k, x, s, a in product(*GRIDS[name]): hi, lo = h.rolling(k).max(), l.rolling(k).min(); half = k//2; g = (dv >= 20e6) & (adr >= a) & (mom.rolling(k).max() > 0) & ((hi - lo)/c <= 2.5*adr*(1.4 if k == 20 else 1)) & (l.rolling(half).min() > l.shift(half).rolling(half).min()) & (c > M[10]) & (c > M[20]) & (c > M[50]) & old; yield (k, x, s, a), P(sig=g, kind=1, trig=hi, stop=hi*(1 - s*adr), lo_r=.005, hi_r=.25, trail=M[x], part_d=4, part_f=.5, be=True)
    if name == 'PIVOT':
        for k, q, s, x in product(*GRIDS[name]): g = (o/y(c) - 1 >= k) & (f['v'] >= 3*y(f['v50'])) & (f['dollars'] >= 50e6) & ((c - l)/rng >= .5) & ((q == 0) | (y(f['up63']) <= .4)) & (pd.Series(np.arange(n) >= 64, c.index)); st = l if s == 'low' else c*(1 - adr); yield (k, q, s, x), P(sig=g, stop=st, lo_r=.01, hi_r=.12, trail=M[x], part_d=4, part_f=1/3, be=True)
    if name == 'VCP':
        hy, ly = h.rolling(252).max(), l.rolling(252).min(); tt = (c > M[50]) & (M[50] > M[150]) & (M[150] > M[200]) & (M[200] > M[200].shift(21)) & (c >= 1.3*ly) & (c >= .75*hy) & (dv >= 20e6) & old; r10 = h.rolling(10).max() - l.rolling(10).min(); p30 = h.shift(10).rolling(30).max() - l.shift(10).rolling(30).min(); dry = sma(f['v'], 10) < f['v50']; hi = h.rolling(10).max(); lo = l.rolling(10).min()
        for a, s, x, k in product(*GRIDS[name]): yield (a, s, x, k), P(sig=tt & dry & (rs >= k) & (r10 <= a*p30), kind=1, trig=hi, stop=np.maximum(lo, hi*(1 - s)), lo_r=.005, hi_r=.10, trail=M[x], part_pct=.2, part_f=.5)
    if name == 'KELL':
        hy = h.rolling(252).max(); under = ((c < E[10]) | (c < E[20])).astype(float); top = np.maximum(E[10], E[20])
        for k, x, m, a in product(*GRIDS[name]): g = (dv >= 50e6) & (adr >= a) & (c >= .75*hy) & (y(under).rolling(5).max() > 0) & (c > top) & (c > y(h).rolling(k).max()) & (c <= 1.2*E[10]) & old & ((m == 0) | mkt); g &= ~y(g).eq(True); yield (k, x, m, a), P(sig=g, stop=l.rolling(k).min(), lo_r=.02, hi_r=.08, trail=E[x], ext=1.3*E[10], part_f=1/3)
    if name == 'SHORT':
        dn = (f['up21'] <= -.2) | (f['up63'] <= -.2); bt = (E[9] > E[21]) & (E[21] > E[50])          # mirrored prices: up here is down in the market
        for p, x, m, a in product(*GRIDS[name]): s = y(E[p]); g = y((dv >= 50e6) & (adr >= a) & dn & bt).eq(True) & (l <= s) & (c > s) & (c > o) & old & ((m == 0) | ~mkt); w = (c - l)/c.abs(); g &= (w >= .02) & (w <= .08); yield (p, x, m, a), P(sig=g, stop=l, lo_r=.01, hi_r=.12, trail=E[x], part_r=3., part_f=.15, hold=15)

@njit(cache=True)
def solo(o, h, l, c, days, width, trail, part_r, part_pct, part_d, part_f, ext, be, hold):
    """The same exits for a plain next-open entry on every given day, each on its own. width = stop distance as a fraction of the close."""
    out = []; n = len(c); one = np.zeros(n, np.bool_); z0 = np.zeros(n); lo_, hi_ = np.zeros(n), np.zeros(n); st = np.zeros(n)          # a gap that leaves under half or over twice the planned stop distance is no trade
    for q in range(len(days)):
        t = days[q]; one[t] = True; st[t] = c[t] - width[q]*abs(c[t]); lo_[t] = .5*width[q]; hi_[t] = 2*width[q]; m = min(n, t + 400); z = sim(o[t:m], h[t:m], l[t:m], c[t:m], one[t:m], 0, 1, z0[t:m], st[t:m], lo_[t:m], hi_[t:m], trail[t:m], part_r, part_pct, part_d, part_f, ext[t:m], be, hold); one[t] = False
        if z: a = z[0]; out.append((t, t + a[1], t + a[2], a[3], a[4], a[5], 0))
    return out

A_ = lambda x: np.ascontiguousarray(np.asarray(x, dtype=float))
def table(z, f, cfg):
    if not len(z): return None
    z = np.array(z); t, j, x = z[:, :3].astype(int).T; e, s, p = z[:, 3:6].T; ix = f['c'].index; r = e - s; short = e[0] < 0; nights = (ix[x] - ix[j]).days.to_numpy(); k = ((abs(e) + abs(p))*f.get('side', SIDE)/100 + abs(e)*f.get('swap', .0174 if short else SWAP)/100*nights)/r
    return pd.DataFrame(dict(cfg=cfg, sig_date=ix[t], entry_date=ix[j], exit_date=ix[x], entry=abs(e), stop=abs(s), exit=abs(p), R=(p - e)/r - k, cost=k, rank=f['up63'].to_numpy()[t]*(-1 if short else 1), width=r/abs(e), pct=100*(p - e)/abs(e)))

def trade(f, cfg, k, kind=None):
    n = len(f['c']); full = lambda x: A_(x) if np.ndim(x) else np.full(n, float(x)); sig = np.asarray(pd.Series(k['sig']).eq(True), bool)
    if not sig.any(): return None
    return table(sim(*(A_(f[x]) for x in 'ohlc'), sig, k['kind'] if kind is None else kind, k['life'], A_(k['trig']), A_(k['stop']), full(k['lo_r']), full(k['hi_r']), np.nan_to_num(A_(k['trail']), nan=-np.inf), k['part_r'], k['part_pct'], k['part_d'], k['part_f'], A_(k['ext']), k['be'], k['hold']), f, '|'.join(map(str, cfg)))

def pool_trades(f, k, pool, widths, rng):
    """Random-entry twin: every day the stock passes the rule's slow screen, same exits, stop widths drawn from the rule's own trades."""
    d = np.flatnonzero(pd.Series(pool).eq(True).to_numpy()); d = d[d >= 260]
    if not len(d): return None
    return table(solo(*(A_(f[x]) for x in 'ohlc'), d, rng.choice(widths, len(d)), np.nan_to_num(A_(k['trail']), nan=-np.inf), k['part_r'], k['part_pct'], k['part_d'], k['part_f'], A_(k['ext']), k['be'], k['hold']), f, 'random')

def screen(name, f, mkt, rs):
    """The slow part of each BASE rule: which stocks are eligible, without the timing."""
    h, l, c, adr, dv = (f[k] for k in ('h', 'l', 'c', 'adr', 'dv')); E = {k: ema(c, k) for k in (9, 21, 50)}; M = {k: sma(c, k) for k in (10, 20, 50, 150, 200)}
    if name == 'LUK': return (dv >= 50e6) & (adr >= .05) & ((f['up21'] >= .3) | (f['up63'] >= .3)) & (E[9] > E[21]) & (E[21] > E[50]) & mkt
    if name == 'LAW': return (dv >= 100e6) & (((h >= h.rolling(60).max()) & (c/l.rolling(20).min() - 1 >= .25)).rolling(16).max() > 0)
    if name == 'KULL': return (dv >= 20e6) & (adr >= .05) & (((f['up21'] >= .25) | (f['up63'] >= .5) | (f['up126'] >= 1.5)).rolling(10).max() > 0) & (c > M[10]) & (c > M[20]) & (c > M[50])
    if name == 'PIVOT': return (dv >= 50e6) & (adr >= .03) & (f['up63'] <= .4)
    if name == 'VCP': return (c > M[50]) & (M[50] > M[150]) & (M[150] > M[200]) & (c >= 1.3*l.rolling(252).min()) & (c >= .75*h.rolling(252).max()) & (dv >= 20e6) & (rs >= .8)
    if name == 'KELL': return (dv >= 50e6) & (adr >= .03) & (c >= .75*h.rolling(252).max()) & mkt
    if name == 'SHORT': return (dv >= 50e6) & (adr >= .04) & ((f['up21'] <= -.2) | (f['up63'] <= -.2)) & (E[9] > E[21]) & (E[21] > E[50]) & ~mkt
