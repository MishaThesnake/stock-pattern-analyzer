"""What if the owner enters late? Same signals, stop distance and exits, but filled at the day's close instead of the open (the latest possible moment that day), or 0.25% / 0.5% worse than the open.
Trades stopped out on the entry day are left out of the close version and counted. Our own data, 50 most traded, 2005 to Mar 2026."""
import sys, types; sys.path[:0] = ['.', 'research/round2']
import numpy as np, pandas as pd, lib
m = types.ModuleType('AlgorithmImports'); m.QCAlgorithm = object; sys.modules['AlgorithmImports'] = m
src = open('quantconnect/third_strategy.py', encoding='utf-8').read().replace('out.append((t0, t, (px', 'out.append((t0, t, j, e, r, px, (px'); g = {}; exec(src, g)
W = lib.panel('stock'); F = g['features']({k: W[k] for k in ('open', 'high', 'low', 'close', 'volume', 'elig', 'mkt')}); days = F['close'].index; C = F['close'].to_numpy(float)
P = [F[x].to_numpy(float) for x in ('open', 'low', 'close', 'atr')] + [days.values.astype('datetime64[D]').astype(np.int64)]; a = int(days.searchsorted(pd.Timestamp('2005-02-01')))
for n in ('DIP', 'DOWN3', 'GAP'):
    s, x, k = g['rules'](F)[n]; S = s.to_numpy(float).copy(); S[:a] = np.nan
    t = pd.DataFrame(g['simulate'](P, g['order'](S), None if x is None else x.to_numpy(bool), **k), columns=['a', 'z', 'j', 'e', 'r', 'px', 'R']); cl = C[t.a, t.j]; ok = (t.z > t.a).to_numpy(); late = t.R - (cl - t.e)/t.r; h = (t.z - t.a)
    print(f"{n}: trades {len(t)}, held median {h.median():.0f} trading days, middle half {h.quantile(.25):.0f}-{h.quantile(.75):.0f}, stopped on day one {100*(~ok).mean():.1f}% | R at the open {t.R.mean():+.3f}; 0.25% worse {(t.R - .0025*t.e/t.r).mean():+.3f}; 0.5% worse {(t.R - .005*t.e/t.r).mean():+.3f} | trades alive after day one: open {t.R[ok].mean():+.3f}, day's close {late[ok].mean():+.3f}")
