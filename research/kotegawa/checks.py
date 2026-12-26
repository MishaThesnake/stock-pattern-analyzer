"""Simulator checks on build data only."""
from rule import *
import survey
_, w = load(BUILD_END); p = Panel(w); t = pick(p, books(p, **KW), START, BUILD_END, **CAP)
bad = n = 0
for cut in ('2019-06-30', '2020-03-15', '2021-01-31', '2021-11-15', '2022-03-31'):      # 1. truncation
    c = T(cut); q = Panel({s: d[:c] for s, d in w.items() if len(d[:c]) > 30}); u = pick(q, books(q, **KW), START, c, **CAP); x, y = (z[z.entry_date <= c].reset_index(drop=True) for z in (t, u))
    same = len(x) == len(y) and (x[['sym', 'side', 'entry_date', 'entry', 'stop']] == y[['sym', 'side', 'entry_date', 'entry', 'stop']]).all().all(); e = x.exit_date < c; print(cut, len(x), len(y), 'entries same:', same, 'closed trades max R diff:', (x.R - y.R)[e].abs().max())
# 2. separate plain re-implementation from the raw coin files, trade by trade
D = []
for r in t.itertuples():
    d = w[r.sym]; i = d.index.get_loc(r.entry_date); pc = d.close.shift(); tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1); atr = tr.iloc[i-20:i].mean(); m = d.close.rolling(20).mean(); sd = d.close.rolling(20).std(ddof=0)
    assert d.open.iloc[i] == r.entry; s = r.entry - r.side*2.5*atr; z = r.side*(d.close - m - r.side*2*sd); assert z.iloc[i-1] > 0 >= z.iloc[i-2], r
    b = w['BTCUSD'].close[:d.index[i-1]]; assert r.side*(b.iloc[-1] - b.iloc[-100:].mean()) > 0
    out = None; want = False
    for j in range(i, len(d)):
        o, h, l, c = d.iloc[j, :4]
        if want or (d.index[j] - r.entry_date).days >= 60: out = (j, o); break
        if r.side*(o - s) <= 0 and j > i: out = (j, o); break
        if (l if r.side > 0 else -h) <= r.side*s: out = (j, s); break
        want = r.side*(c - m.iloc[j]) < 0
    j, x = out or (len(d) - 1, d.close.iloc[-1]); days = (d.index[j] - r.entry_date).days; cost = (r.entry + x)*.00115 + (r.entry + x)/2*.30/365*days; D.append((r.side*(x - r.entry) - cost)/(2.5*atr) - r.R)
print('re-implementation, trades', len(D), 'largest R difference', np.abs(D).max())
