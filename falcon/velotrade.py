"""The six long setups from velotrade.com/blog/swing-trading-strategies (read 2026-12-20), coded once and not tuned.
Row t uses bars <= t. Columns: v_x signal, s_x stop, t_x target, m_x optional half-target, r_x=1 caps the target at 2R."""
import numpy as np, pandas as pd
from .strategies import rsi
NAMES = ('pullback', 'retest', 'srbounce', 'fib', 'rsidiv', 'flag')

def add(f):
    o, h, l, c, v, atr, ma50 = (f[k].to_numpy(float) for k in ('open', 'high', 'low', 'close', 'volume', 'atr', 'ma50'))
    ema = f.close.ewm(span=20, adjust=False).mean().to_numpy(); rs = rsi(f.close, 14).to_numpy(); n = len(f)
    R = {p+x: np.full(n, np.nan) for p in 'stm' for x in NAMES}; V = {x: np.zeros(n, bool) for x in NAMES}
    def hit(x, t, stop, tgt, mid=np.nan):
        if stop < c[t] < tgt or (np.isinf(tgt) and stop < c[t]): V[x][t] = True; R['s'+x][t], R['t'+x][t], R['m'+x][t] = stop, tgt, mid
    brk = None; lows = []                                    # brk = (bar, resistance, height)
    for t in range(80, n):
        a = atr[t]
        if not a > 0 or np.isnan(ma50[t]): continue
        up = c[t] > o[t]; reject = up and c[t] > (h[t]+l[t])/2
        # 1 pullback to a rising 20 EMA; target = prior swing high or 2R, whichever is closer
        if (up and c[t] > h[t-1] and c[t] > ema[t] > ema[t-5] and c[t] > ma50[t] and (l[t-4:t+1] <= ema[t-4:t+1]).any()
                and (c[t-4:t+1] > ema[t-4:t+1] - atr[t-4:t+1]).all() and h[t-19:t+1].max() > h[t-39:t-19].max()):
            ph = h[t-19:t].max(); hit('pullback', t, l[t-4:t+1].min() - .1*a, ph if ph > c[t] + .5*a else np.inf)
        # 2 breakout of a 40-day base (height <= 8 ATR), then a retest within 15 days
        if brk:
            b, res, ht = brk
            if t-b > 15 or c[t] < res: brk = None
            elif t > b and l[t] <= res + .25*a and reject: hit('retest', t, l[t] - .25*a, res + ht); brk = None
        if not brk:
            res, flo = h[t-40:t].max(), l[t-40:t].min()
            if c[t] > res and c[t-1] <= res and res - flo <= 8*a: brk = (t, res, res - flo)
        # 3 bounce at the floor of a flat 60-day range with two separate touches each side
        hi, lo = h[t-60:t].max(), l[t-60:t].min(); T = np.flatnonzero(h[t-60:t] >= hi - .5*a); B = np.flatnonzero(l[t-60:t] <= lo + .5*a)
        if (hi - lo >= 4*a and np.ptp(T) >= 10 and np.ptp(B) >= 10 and abs(ma50[t]/ma50[t-20] - 1) < .02 and l[t] <= lo + .5*a and reject and c[t] > lo):
            hit('srbounce', t, min(l[t], lo) - .5*a, hi, (hi+lo)/2)
        # 4 fibonacci: leg of >= 6 ATR that peaked 3-20 days ago
        k = t-40 + int(np.argmax(h[t-40:t+1]))
        if 3 <= t-k <= 20:
            j = k-40 + int(np.argmin(l[max(k-40, 0):k+1])) if k >= 40 else int(np.argmin(l[:k+1])); leg = h[k] - l[j]
            z = lambda q: h[k] - q*leg
            if leg >= 6*a and c[t] > ma50[t] and z(.618) <= l[t] <= z(.382) and c[k+1:t+1].min() > z(.618) and reject: hit('fib', t, z(.786), h[k])
        # 5 bullish RSI divergence between confirmed pivot lows, entered when price closes above the swing high between them
        p = t-3
        if l[p] == l[p-3:p+4].min(): lows.append(p)
        if len(lows) > 1:
            q, p = lows[-2], lows[-1]
            if 5 <= p-q <= 40 and t-p <= 20 and l[p] < l[q] and rs[p] > rs[q] and rs[q] < 35:
                sh = h[q:p+1].max()
                if c[t] > sh >= c[t-1]: hit('rsidiv', t, l[p:t+1].min() - .1*a, np.inf)
        # 6 flag: pole of >= 5 ATR in <= 10 days, 5-15 day pause on lighter volume holding half the pole
        k = t-16 + int(np.argmax(h[t-16:t]))
        if 5 <= t-k <= 15:
            j = k-10 + int(np.argmin(l[k-10:k+1])); pole = h[k] - l[j]; fl = l[k+1:t].min()
            line = np.polyval(np.polyfit(np.arange(t-k-1), h[k+1:t], 1), t-k-1)
            if (pole >= 5*a and fl >= h[k] - .5*pole and c[t] > line and c[t-1] <= line + .25*a and c[t] > h[t-1]
                    and (v[j:k+1].mean() > v[k+1:t].mean() or v[k] == 0)): hit('flag', t, fl - .1*a, c[t] + pole)
    for x in NAMES:
        f['v_'+x] = V[x] & np.r_[True, ~V[x][:-1]]; f['s_'+x], f['t_'+x], f['m_'+x] = R['s'+x], R['t'+x], R['m'+x]; f['g_v_'+x] = 50.
        f['r_'+x] = float(x in ('pullback', 'rsidiv', 'flag'))
    return f
