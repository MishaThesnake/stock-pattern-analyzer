"""Recomputes every saved hold-out trade from the raw coin files with plain separate code. Selects nothing and tries no variant."""
from lib import *
_, w = load(END); t = pd.read_csv('research/kotegawa/trades.csv', parse_dates=['entry_date', 'exit_date']); D = []; B = w['BTCUSD'].close; V = pd.DataFrame({s: (d.close*d.volume).rolling(20).mean() for s, d in w.items()})
for r in t.itertuples():
    k = 1 if r.side == 'long' else -1; d = w[r.sym]; i = d.index.get_loc(r.entry_date); pc = d.close.shift(); tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1); atr = tr.iloc[i-20:i].mean(); m = d.close.rolling(20).mean(); sd = d.close.rolling(20).std(ddof=0)
    z = k*(d.close - m - k*2*sd); b = B[:d.index[i-1]]; assert d.open.iloc[i] == r.entry and z.iloc[i-1] > 0 >= z.iloc[i-2] and k*(b.iloc[-1] - b.iloc[-100:].mean()) > 0 and (V.loc[d.index[i-1]] > V.at[d.index[i-1], r.sym]).sum() < 30
    s = r.entry - k*2.5*atr; out = None; want = False
    for j in range(i, len(d)):
        o, h, l, c = d.iloc[j, :4]
        if want or (d.index[j] - r.entry_date).days >= 60 or (j > i and k*(o - s) <= 0): out = (j, o); break
        if (l if k > 0 else -h) <= k*s: out = (j, s); break
        want = k*(c - m.iloc[j]) < 0
    j, x = out or (len(d) - 1, d.close.iloc[-1]); n = (d.index[j] - r.entry_date).days; D.append((k*(x - r.entry) - (r.entry + x)*.00115 - (r.entry + x)/2*.30/365*n)/(2.5*atr) - r.R)
wk = t.entry_date.dt.to_period('W').value_counts().max(); print('trades', len(D), 'largest R difference', np.abs(D).max(), 'most in a week', wk, 'most in a day', t.entry_date.value_counts().max())
