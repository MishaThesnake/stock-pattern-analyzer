"""Checks of the final rule on build data: an independent bar-by-bar replay of signal, fill, stop, exit and cost, and unchanged trades after cutting the data."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rule import *
def replay(m, i, side):
    """Uses only bars up to i for the signal, then walks forward one bar at a time."""
    c, h, l, o = m.c, m.h, m.l, m.o; mean = lambda q, n: sum(c[q-n+1:q+1])/n; A = sum(max(h[q], c[q-1]) - min(l[q], c[q-1]) for q in range(i - 19, i + 1))/20
    assert side*(c[i] - mean(i, 200)) > 0 and side*(c[i] - mean(i, 5)) < 0 and side*(c[i] - c[i-5]) < -2.5*A
    e = o[i+1]; st = e - side*5*A; q = i + 1; go = False
    while True:
        if q >= len(c): q -= 1; px = c[q]; break
        if go or q == i + 11: px = o[q]; break
        if (l[q] <= st) if side > 0 else (h[q] >= st): px = st if q == i + 1 else (min(o[q], st) if side > 0 else max(o[q], st)); break
        go = side*(c[q] - mean(q, 5)) > 0; q += 1
    return (side*(px - e) - (e + px)*m.cost['side']/100 - e*m.cost['swap'][0 if side > 0 else 1]/100*(m.idx[q] - m.idx[i+1]).days)/(5*A)
W = load(); t = portfolio(W, SIG, **KW); d = max(abs(replay(W[x.sym], x.bar, 1 if x.side == 'long' else -1) - x.R) for x in t.itertuples()); print('trades', len(t), 'largest R difference', d); assert d < 1e-9
for cut in ('2009-06-30', '2013-02-14', '2016-08-31'):
    z = portfolio(load(end=pd.Timestamp(cut), minbars=30), SIG, **KW); a = t[t.entry_date < cut].reset_index(drop=True); ok = len(a) == len(z) and (a[['sym', 'side', 'entry_date', 'entry', 'stop']] == z[['sym', 'side', 'entry_date', 'entry', 'stop']]).all().all(); print(cut, len(z), 'same trades:', ok); assert ok
