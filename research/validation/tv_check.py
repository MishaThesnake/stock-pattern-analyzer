"""Cross-check with TradingView: the Pine 'Smooth Leaders' rule, one stock, rebuilt in Python on our data. Prints our trades for comparison with TradingView's list."""
import sys, numpy as np, pandas as pd
sys.path[:0] = ['.']
from falcon import data
sym = sys.argv[1] if len(sys.argv) > 1 else 'V'
sys.path.insert(0, 'research/round2'); import lib; W = lib.panel('stock'); d = pd.DataFrame({k: W[k][sym] for k in ('open','high','low','close')}).dropna(); m = data.stooq()['US500'].close
c, o, h, l = d.close, d.open, d.high, d.low
ret = c.pct_change(); smooth = (c/c.shift(126) - 1)/(ret.rolling(126).std(ddof=0)*np.sqrt(126))
tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1); atr = tr.rolling(20).mean()
mk = m.reindex(d.index).ffill(); mok = mk > m.rolling(200).mean().reindex(d.index).ffill()
wk = pd.Series(d.index.to_period('W'), d.index); new = wk != wk.shift()
sig = new & (smooth >= 1.95) & mok & (3*atr < .5*c)
out, i, n = [], 0, len(d)
while i < n - 1:
    if not sig.iat[i]: i += 1; continue
    a = i + 1; e = o.iat[a]; r = max(3*atr.iat[i], .005*c.iat[i]); st = e - r; ex = None
    for k in range(a, min(a + 20, n)):
        if l.iat[k] <= st: ex = (k, min(st, o.iat[k]) if k > a else st, 'stop'); break
    if ex is None: k = a + 20; ex = (k, o.iat[k], 'time') if k < n else (n - 1, c.iat[-1], 'open')
    out.append((d.index[a].date(), d.index[ex[0]].date(), round(100*(ex[1]/e - 1), 2), ex[2])); i = ex[0]
for t in out: print(*t)
