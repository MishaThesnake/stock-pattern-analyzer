"""Simulator checks, on build data only: (1) cutting the data leaves earlier trades unchanged, (2) fills are the next bar's open, (3) a plain bar-by-bar replay gives the same R."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib import *
from build import breakout, agree, fx_rank, _X

def replay(m, i, side, k):
    """Independent trailing-stop replay, one bar at a time."""
    tr = [max(m.h[q], m.c[q-1]) - min(m.l[q], m.c[q-1]) for q in range(i - 19, i + 1)]; r = k*sum(tr)/20; e = m.o[i+1]; stop = e - side*r; best = None
    for q in range(i + 1, min(len(m.c), i + 251)):
        if (m.l[q] <= stop) if side > 0 else (m.h[q] >= stop):
            px = stop if q == i + 1 else (min(m.o[q], stop) if side > 0 else max(m.o[q], stop)); break
        best = m.c[q] if best is None else (max(best, m.c[q]) if side > 0 else min(best, m.c[q])); cand = best - side*r; stop = max(stop, cand) if side > 0 else min(stop, cand)
    else:
        q = i + 251
        if q < len(m.c): px = m.o[q]
        else: q = len(m.c) - 1; px = m.c[q]
    cost = (e + px)*m.cost['side']/100 + e*m.cost['swap'][0 if side > 0 else 1]/100*(m.idx[q] - m.idx[i+1]).days
    return q, (side*(px - e) - cost)/r

if __name__ == '__main__':
    W = load(); kw = dict(k=3, per_leg=2, cap=.2)
    for name, mk in (('breakout 50', lambda w: breakout(50, 250)), ('agree', lambda w: agree((20, 60, 250))), ('currency rank', lambda w: fx_rank(w, 60, 3, 20))):
        _X.clear(); full = portfolio(W, mk(W), **kw); worst = 0; key = ['sym', 'side', 'entry_date', 'entry', 'stop']
        for cut in ('2009-06-30', '2012-03-15', '2015-11-04'):
            w = load(end=pd.Timestamp(cut)); _X.clear(); t = portfolio(w, mk(w), **kw); a = full[full.entry_date < cut][key].reset_index(drop=True)
            same = len(a) == len(t) and (a[['sym', 'side', 'entry_date']] == t[['sym', 'side', 'entry_date']]).all().all() and np.allclose(a[['entry', 'stop']], t[['entry', 'stop']])
            z = full[full.exit_date < cut].merge(t, on=['sym', 'entry_date']); print(name, cut, 'trades', len(t), 'identical entries:', same, '| closed trades same R:', np.allclose(z.R_x, z.R_y))
        d = [abs(replay(W[x.sym], x.bar, 1 if x.side == 'long' else -1, 3)[1] - x.R) for x in full.itertuples()]; nx = all(W[x.sym].o[x.bar + 1] == x.entry for x in full.itertuples())
        print(name, 'largest R difference against the bar-by-bar replay:', round(max(d), 9), '| filled at next open:', nx, '| largest number of entries in a week:', full.groupby(full.entry_date.dt.to_period('W')).size().max())
