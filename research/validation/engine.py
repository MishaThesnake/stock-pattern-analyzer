"""Second engine, written separately from falcon/engine.py. Signals on bar t, fills on bar t+1. Shorts are traded on mirrored (negative) prices."""
import sys; sys.path[:0] = ['.', 'research/lab', 'research/round2', 'research/round3', 'research/champions', 'research/validation']
import numpy as np, pandas as pd
from numba import njit
COST = dict(stock=(.07, .0220), crypto=(.115, .0822), metal=(.0164, .026), index=(.02, .026))          # % a side (half spread + commission + slippage), % a night
INF = np.inf

@njit(cache=True)
def legs(O, H, L, C, A, sig, lim, sabs, sdist, cap, tabs, tcap, mid, tp, fr, be, X, Tr, Tr2, late_trail, atr_trail, hold, delay, strict, day):
    """One position at a time. sabs: stop price, or nan to use sdist (at most cap x price). tabs/tcap: target price and its limit in R. mid: half off here. tp/fr: extra part exits in R.
    X: leave when the close is above it. Tr: leave when the close is below it (Tr2 instead once a close was 6R up); late_trail: only after a part exit. Rows: signal, entry, exit bar, entry price, risk, average exit price, still open, financed value (price x days on the part still held)."""
    out = []; n = len(C); free = 0
    for t in sig:
        j = t + 1 + delay
        if j >= n or j < free: continue
        intr = False
        if lim[t] == lim[t]:
            if L[j] > lim[t] or (strict and L[j] >= lim[t]): continue
            e = min(O[j], lim[t]); intr = O[j] > lim[t]
        else: e = O[j]
        r = e - sabs[t] if sabs[t] == sabs[t] else min(cap*abs(e), sdist[t])
        if not (r > 0 and r < .9*abs(e)): continue
        tg = min(tabs[t] if tabs[t] == tabs[t] else INF, e + tcap*r)
        if not tg > e: continue
        m = mid[t] if mid[t] == mid[t] and mid[t] > e else INF
        st = e - r; left = 1.; got = 0.; leave = False; bars = 0; mc = -INF; hc = -INF; part = False; fin = 0.; lv = np.zeros(3, np.bool_); k = j; px = np.nan; op = False
        while True:
            if k >= n: k = n - 1; px = C[k]; op = True; break
            if k > j: fin += left*abs(C[k-1])*(day[k] - day[k-1])
            if leave: px = O[k]; break
            if L[k] <= st: px = st if k == j else min(O[k], st); break
            bars += 1
            if not (intr and k == j):
                if not part and H[k] >= m: q = m if k == j else max(O[k], m); got += .5*q; left -= .5; part = True
                for z in range(3):
                    if not lv[z] and fr[z] > 0 and H[k] >= e + tp[z]*r: q = e + tp[z]*r if k == j else max(O[k], e + tp[z]*r); got += fr[z]*q; left -= fr[z]; lv[z] = True; part = True
                if left < 1e-9: px = 0.; break
                if H[k] >= tg: px = tg if k == j else max(O[k], tg); break
                if (H[k] - e)/r >= be: st = max(st, e)
            mc = max(mc, (C[k] - e)/r); hc = max(hc, C[k])
            if atr_trail > 0 and A[k] == A[k]: st = max(st, hc - atr_trail*A[k])
            if C[k] > X[k] or bars >= hold: leave = True
            if (part or not late_trail) and C[k] < (Tr2[k] if mc >= 6 else Tr[k]): leave = True
            k += 1
        out.append((float(t), float(j), float(k), e, r, got + left*px, 1. if op else 0., fin)); free = k
    return out

def run(b, sig, **p):
    """b: dict o h l c a (arrays), day (int days). p: any of the settings above; missing ones are off."""
    n = len(b['c']); nan = np.full(n, np.nan); f = lambda k, v: np.ascontiguousarray(p[k], dtype=float) if k in p and p[k] is not None else np.full(n, v); s = np.asarray(sig); s = np.flatnonzero(s) if s.dtype == bool else s
    z = legs(b['o'], b['h'], b['l'], b['c'], b['a'], s.astype(np.int64), f('lim', np.nan), f('sabs', np.nan), f('sdist', np.nan), p.get('cap', INF), f('tabs', np.nan), p.get('tcap', INF), f('mid', np.nan), np.array(p.get('tp', (0, 0, 0)), float), np.array(p.get('fr', (0, 0, 0)), float), p.get('be', INF), f('X', INF), f('Tr', -INF), f('Tr2', -INF) if 'Tr2' in p else f('Tr', -INF), p.get('late_trail', False), p.get('atr_trail', 0.), p.get('hold', 10**6), p.get('delay', 0), p.get('strict', True), b['day'])
    return np.array(z) if z else np.zeros((0, 8))

def price_R(z, day, cls, mult=1.):
    """R after costs, and the spread and commission part."""
    side, night = COST[cls]; e, r, x = z[:, 3], z[:, 4], z[:, 5]; c = side/100*(abs(e) + abs(x))/r; return (x - e)/r - mult*c - night/100*z[:, 7]/r, c

@njit(cache=True)
def pick(t0, t1, slots, newday):
    """Trades already sorted by entry day and rank. t0, t1: days. A trade that ends today still holds its place."""
    n = len(t0); keep = np.zeros(n, np.bool_); ends = np.full(slots, -1); day = -1; new = 0
    for i in range(n):
        if t0[i] != day: day = t0[i]; new = 0
        if new >= newday: continue
        for s in range(slots):
            if ends[s] < t0[i]: ends[s] = max(t1[i], t0[i]); keep[i] = True; new += 1; break
    return keep

def account(t, slots=8, newday=99):
    if not len(t): return t
    t = t.sort_values(['entry_date', 'rank', 'sym'], ascending=[True, False, True], kind='stable'); D = lambda x: x.to_numpy().astype('datetime64[D]').astype(np.int64); return t[pick(D(t.entry_date), D(t.exit_date), slots, newday)].reset_index(drop=True)

def daily(t, closes, risk=.01):
    """Daily account returns with open trades marked at the close. t: entry_date, exit_date, sym, d (1/-1), e, r (positive prices), R, cost. closes: date x sym. Part exits are booked at the final exit."""
    ix = closes.index; out = np.zeros(len(ix)); V = {s: closes[s].ffill().to_numpy() for s in t.sym.unique()}; a = ix.searchsorted(t.entry_date.dt.normalize()); z = np.minimum(ix.searchsorted(t.exit_date.dt.normalize()), len(ix) - 1)
    for i, x in enumerate(t.itertuples()):
        p = x.d*(V[x.sym][a[i]:z[i]] - x.e)/x.r - x.cost/2; p = np.r_[0., np.where(np.isfinite(p), p, 0.), x.R]; out[a[i]:a[i]+len(p)-1] += np.diff(p)
    return pd.Series(risk*out, ix)
