"""Python twin of pine/falcon_check.pine on our long stock data, for trade-by-trade comparison with TradingView.
usage: tv_check4.py SYMBOL 'RSI-2 dip'|'Market dip'|'Breakout'|'Gap up'"""
import sys, numpy as np, pandas as pd
sys.path[:0] = ['.', 'research/round2']
import lib
from falcon import data
sym, which = sys.argv[1], sys.argv[2]
W = lib.panel('stock'); d = pd.DataFrame({k: W[k][sym] for k in ('open', 'high', 'low', 'close', 'volume')}).dropna(subset=['close'])
o, h, l, c, v = (d[k] for k in ('open', 'high', 'low', 'close', 'volume'))
def rsi(x, n): dd = x.diff(); u = dd.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); w = (-dd.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean(); return 100 - 100/(1 + u/w.replace(0, 1e-12))
m = data.stooq()['US500'].close; mk = m.reindex(d.index).ffill(); mok = mk > m.rolling(200).mean().reindex(d.index).ffill(); mr = rsi(m, 2).reindex(d.index).ffill()
tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1); a14, a20 = tr.rolling(14).mean(), tr.rolling(20).mean()
ma5, ma50, ma200 = (c.rolling(n).mean() for n in (5, 50, 200))
wk = pd.Series(d.index.to_period('W'), d.index); low = mr < 10; first = low & ~wk.where(low).duplicated()
sig = {'RSI-2 dip': (c > ma50) & (ma50 > ma200) & (rsi(c, 2) < 10), 'Market dip': first & mok, 'Breakout': (c > c.shift().rolling(20).max()) & mok,
       'Gap up': (o >= 1.05*c.shift()) & (c >= o) & (v >= 2*v.shift().rolling(50).mean()) & mok}[which]
sd = 2.5*a14 if which == 'RSI-2 dip' else 2.5*a20 if which == 'Market dip' else 3*a20
hold = {'RSI-2 dip': 10, 'Market dip': 5, 'Gap up': 60}.get(which, 10**9)
n, i, out = len(d), 0, []
while i < n - 1:
    if not sig.iat[i] or not sd.iat[i] > 0: i += 1; continue
    j = i + 1
    if which == 'RSI-2 dip':
        lim = c.iat[i] - .5*a14.iat[i]
        if l.iat[j] > lim: i += 1; continue
        e = min(o.iat[j], lim)
    else: e = o.iat[j]
    st = e - sd.iat[i]; k = j; bars = 0; px = None; why = ''
    while k < n:
        if l.iat[k] <= st: px = st if k == j else min(o.iat[k], st); why = 'stop'; break
        bars += 1
        x = {'RSI-2 dip': c.iat[k] > ma5.iat[k] or bars >= hold, 'Breakout': c.iat[k] < ma50.iat[k]}.get(which, bars >= hold)
        if x:
            k += 1
            if k < n: px = o.iat[k]; why = 'rule'
            break
        k += 1
    if px is None: px = c.iat[-1]; k = n - 1; why = 'open'
    out.append((d.index[j].date(), d.index[min(k, n - 1)].date(), round(100*(px/e - 1), 2), why)); i = k
print(len(out), 'trades')
for t in out: print(*t)
