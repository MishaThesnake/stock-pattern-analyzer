"""The nine strategies of the first brief and the Velotrade page on daily bars, with neighbours of each setting. Velotrade's rules are written again here, apart from falcon/velotrade.py, so the two can be compared."""
from itertools import product
import numpy as np, pandas as pd
from numba import njit
from engine import INF
GRID = dict(A1=((10, 5, 15), (2.5, 2., 3.), (5, 3, 10)), A2=((20, 15, 30), (2., 1.5, 2.5), (50, 30, 80)), A3=((.10, .08, .12), (2.5, 2., 3.), (25, 20, 30)),
    B1=((20, 15, 30), (1., .8, 1.25), (1., .75, 1.5)), B2=((40, 30, 55), (1., .8, 1.25), (1., .75, 1.5)), B3=((60, 45, 80), (1., .8, 1.25), (1., .75, 1.25)), B4=((6., 5., 8.), (1., .8, 1.25), (1., .75, 1.5)), B5=((14, 10, 20), (1., .8, 1.25), (1., .75, 1.5)), B6=((5., 4., 6.5), (1., .8, 1.25), (1., .75, 1.5)))
NAME = dict(A1='RSI-2 dip', A2='Minervini breakout', A3='Kotegawa dip', B1='MA pullback', B2='Breakout retest', B3='Range bounce', B4='Fibonacci pullback', B5='RSI divergence', B6='Bull flag')
sma = lambda c, n: c.rolling(n).mean()
def rsi(c, n): d = c.diff(); u = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); w = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean(); return 100 - 100/(1 + u/w.replace(0, 1e-12))
def atr(d, n=14): p = d.close.shift(); return pd.concat([d.high - d.low, (d.high - p).abs(), (d.low - p).abs()], axis=1).max(axis=1).rolling(n).mean()

@njit(cache=True)
def b1(O, H, L, C, A, M50, E):
    n = len(C); S = np.zeros(n, np.bool_); st = np.full(n, np.nan); tg = np.full(n, np.nan)
    for t in range(80, n):
        a = A[t]
        if not (a > 0 and M50[t] == M50[t]) or not (C[t] > O[t] and C[t] > H[t-1] and C[t] > E[t] and E[t] > E[t-5] and C[t] > M50[t]): continue
        dip = False; ok = True
        for i in range(t-4, t+1): dip |= L[i] <= E[i]; ok &= C[i] > E[i] - A[i]
        if dip and ok and H[t-19:t+1].max() > H[t-39:t-19].max():
            ph = H[t-19:t].max(); S[t] = True; st[t] = L[t-4:t+1].min() - .1*a; tg[t] = ph if ph > C[t] + .5*a else np.inf
    return S, st, tg, np.full(n, np.nan)
@njit(cache=True)
def b2(O, H, L, C, A, M50, N):
    n = len(C); S = np.zeros(n, np.bool_); st = np.full(n, np.nan); tg = np.full(n, np.nan); b = -1; res = 0.; ht = 0.
    for t in range(max(80, N), n):
        a = A[t]
        if not (a > 0 and M50[t] == M50[t]): continue
        if b >= 0:
            if t - b > 15 or C[t] < res: b = -1
            elif t > b and L[t] <= res + .25*a and C[t] > O[t] and C[t] > (H[t] + L[t])/2:
                s = L[t] - .25*a
                if s < C[t] < res + ht: S[t] = True; st[t] = s; tg[t] = res + ht
                b = -1
        if b < 0:
            u, f = H[t-N:t].max(), L[t-N:t].min()
            if C[t] > u and C[t-1] <= u and u - f <= 8*a: b, res, ht = t, u, u - f
    return S, st, tg, np.full(n, np.nan)
@njit(cache=True)
def b3(O, H, L, C, A, M50, N):
    n = len(C); S = np.zeros(n, np.bool_); st = np.full(n, np.nan); tg = np.full(n, np.nan); mi = np.full(n, np.nan)
    for t in range(max(80, N), n):
        a = A[t]
        if not (a > 0 and M50[t] == M50[t] and M50[t-20] == M50[t-20]): continue
        u, f = H[t-N:t].max(), L[t-N:t].min()
        if not (u - f >= 4*a and abs(M50[t]/M50[t-20] - 1) < .02 and L[t] <= f + .5*a and C[t] > O[t] and C[t] > (H[t] + L[t])/2 and C[t] > f): continue
        i = np.flatnonzero(H[t-N:t] >= u - .5*a); q = np.flatnonzero(L[t-N:t] <= f + .5*a)
        if i[-1] - i[0] >= 10 and q[-1] - q[0] >= 10 and C[t] < u: S[t] = True; st[t] = min(L[t], f) - .5*a; tg[t] = u; mi[t] = (u + f)/2
    return S, st, tg, mi
@njit(cache=True)
def b4(O, H, L, C, A, M50, G):
    n = len(C); S = np.zeros(n, np.bool_); st = np.full(n, np.nan); tg = np.full(n, np.nan)
    for t in range(80, n):
        a = A[t]
        if not (a > 0 and C[t] > M50[t]): continue
        k = t - 40 + int(np.argmax(H[t-40:t+1]))
        if not 3 <= t - k <= 20: continue
        z = max(k - 40, 0); g = H[k] - L[z:k+1].min()
        if g >= G*a and H[k] - .618*g <= L[t] <= H[k] - .382*g and C[k+1:t+1].min() > H[k] - .618*g and C[t] > O[t] and C[t] > (H[t] + L[t])/2 and C[t] < H[k]: S[t] = True; st[t] = H[k] - .786*g; tg[t] = H[k]
    return S, st, tg, np.full(n, np.nan)
@njit(cache=True)
def b5(O, H, L, C, A, M50, R):
    n = len(C); S = np.zeros(n, np.bool_); st = np.full(n, np.nan); q = -1; p = -1
    for t in range(80, n):
        a = A[t]
        if not (a > 0 and M50[t] == M50[t]): continue
        if L[t-3] == L[t-6:t+1].min(): q, p = p, t - 3
        if q >= 0 and 5 <= p - q <= 40 and t - p <= 20 and L[p] < L[q] and R[p] > R[q] and R[q] < 35:
            s = H[q:p+1].max()
            if C[t] > s >= C[t-1]: S[t] = True; st[t] = L[p:t+1].min() - .1*a
    return S, st, np.where(S, np.inf, np.nan), np.full(n, np.nan)
@njit(cache=True)
def b6(O, H, L, C, A, M50, V, G):
    n = len(C); S = np.zeros(n, np.bool_); st = np.full(n, np.nan); tg = np.full(n, np.nan)
    for t in range(80, n):
        a = A[t]
        if not (a > 0 and M50[t] == M50[t]): continue
        k = t - 16 + int(np.argmax(H[t-16:t]))
        if not 5 <= t - k <= 15: continue
        pole = H[k] - L[k-10:k+1].min(); j = k - 10 + int(np.argmin(L[k-10:k+1])); f = L[k+1:t].min(); m = t - k - 1; y = H[k+1:t]; xb = (m - 1)/2; sl = 0.; vv = 0.
        for i in range(m): sl += (i - xb)*y[i]; vv += (i - xb)**2
        line = y.mean() + sl/vv*(m - xb)
        if pole >= G*a and f >= H[k] - .5*pole and C[t] > line and C[t-1] <= line + .25*a and C[t] > H[t-1] and (V[j:k+1].mean() > V[k+1:t].mean() or V[k] == 0): S[t] = True; st[t] = f - .1*a; tg[t] = C[t] + pole
    return S, st, tg, np.full(n, np.nan)

def orders(st, d, cls, rs, g):
    """(signal, settings for engine.run) for one market and one grid setting g. rs: strength rank 0-1, stocks only."""
    c, a = d.close, d['atr']; x, s, y = g; n = len(c); nan = np.full(n, np.nan)
    if st == 'A1': return ((c > d.m50) & (d.m50 > d.m200) & (rsi(c, 2) < x) & (rs >= .8)).to_numpy(), dict(lim=c - .5*a, sdist=s*a, X=sma(c, y), hold=10)
    if st == 'A2':
        lo, hi = d.low.rolling(252).min(), d.high.rolling(252).max(); T = (c > d.m50) & (d.m50 > d.m150) & (d.m150 > d.m200) & (d.m200 > d.m200.shift(22)) & (c >= .75*hi) & lo.notna()
        if cls in ('stock', 'crypto'): T &= c >= 1.3*lo
        if cls == 'stock': T &= rs >= .7
        return (T & (c > d.high.shift().rolling(x).max())).to_numpy(), dict(sdist=s*a, cap=.04*s, be=2., tp=(3, 0, 0), fr=(.5, 0, 0), Tr=sma(c, y), Tr2=sma(c, 10), late_trail=True)
    if st == 'A3': m = sma(c, y); ok = c < (1 - x)*m; return (ok & d.m200.notna() if cls != 'crypto' else ok).to_numpy(), dict(sdist=s*a, X=m, hold=20)
    P = [d[k].to_numpy(float) for k in ('open', 'high', 'low', 'close', 'atr', 'm50')]; cc = P[3]
    if st == 'B1': z = b1(*P, c.ewm(span=x, adjust=False).mean().to_numpy())
    if st == 'B2': z = b2(*P, x)
    if st == 'B3': z = b3(*P, x)
    if st == 'B4': z = b4(*P, x)
    if st == 'B5': z = b5(*P, rsi(c, x).to_numpy())
    if st == 'B6': z = b6(*P, d.volume.to_numpy(float), x)
    S, sa, ta, mi = z; S = S & np.r_[True, ~S[:-1]]; far = lambda v, k: cc + k*(v - cc)
    return S, dict(sabs=cc - s*(cc - sa), tabs=np.where(np.isinf(ta), np.inf, far(ta, y)), mid=far(mi, y), tcap=2*y if st in ('B1', 'B5', 'B6') else INF, hold=30)
