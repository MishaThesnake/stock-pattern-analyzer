"""Shared bench for the QuantConnect ideas: rules from quantconnect/third_strategy.py, plus RSI2 with its limit entry. Terms: PROTOCOL.md here."""
import sys, types; sys.path[:0] = ['.', 'research/round2']
import numpy as np, pandas as pd, lib
m = types.ModuleType('AlgorithmImports'); m.QCAlgorithm = object; sys.modules['AlgorithmImports'] = m
G = {}; exec(open('quantconnect/third_strategy.py', encoding='utf-8').read(), G); SIDE, NIGHT = G['SIDE'], G['NIGHT']
W = lib.panel('stock'); F = G['features']({k: W[k] for k in ('open', 'high', 'low', 'close', 'volume', 'elig', 'mkt')})
c, p = F['close'], F['close'].shift(); days = c.index; N = days.values.astype('datetime64[D]').astype(np.int64); names = list(c); START = int(days.searchsorted(pd.Timestamp('2005-02-01')))
F['atr14'] = np.maximum(F['high'] - F['low'], np.maximum((F['high'] - p).abs(), (F['low'] - p).abs())).rolling(14).mean()
d = c.diff(); u, v = d.clip(lower=0).ewm(alpha=.5, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); F['rsi2'] = 100 - 100/(1 + u/v.replace(0, 1e-12))
O, H, L, C = (F[k].to_numpy(float) for k in ('open', 'high', 'low', 'close'))

def rules():
    R = G['rules'](F); s = F['raw'].where(F['elig'] & (F['rs'] >= .8) & (c > F['ma50']) & (F['ma50'] > F['ma200']) & (F['rsi2'] < 10))
    return dict(RSI2=(s, c > F['ma5'], dict(k=2.5, hold=10, per=8, slots=8, atr='atr14', lim=.5)), DIP=R['DIP'], DOWN3=R['DOWN3'])

def sim(S, X, k, hold, per, slots, atr='atr', lim=None, day1=True, cap=None, sector=None, start=START):
    """Same order of events as third_strategy.simulate. lim: buy limit this many ATR under the close, for one day. day1: stop works on the entry day. cap: most open per sector."""
    S = S.to_numpy(float).copy(); S[:start] = np.nan; score = G['order'](S); X = None if X is None else X.to_numpy(bool); A = F[atr].to_numpy(float); held, out = {}, []
    def close(j, t, px): e, r, _, t0, s = held.pop(j)[:5]; out.append((s, t0, t, j, e, r, (px - e - SIDE*(px + e) - NIGHT*e*(N[t] - N[t0]))/r))
    for t in range(1, len(N)):
        late, gone = 0, set()
        for j in list(held):
            q = held[j]
            if C[t, j] != C[t, j]:
                if N[t] - N[q[7]] > 10 or t == len(N) - 1: close(j, t, q[8])
                continue
            if q[6]: close(j, t, O[t, j])
            elif L[t, j] <= q[2]:
                if O[t, j] > q[2]: late += 1; gone.add(j)
                close(j, t, min(O[t, j], q[2]))
            else:
                q[5] += 1; q[7], q[8] = t, C[t, j]; q[6] = q[5] >= hold or X is not None and bool(X[t, j])
                if t == len(N) - 1: close(j, t, C[t, j])
        new = 0
        for j in score.get(t - 1, ()):
            if new >= per or len(held) + late >= slots: break
            o, a = O[t, j], A[t-1, j]
            if j in held or j in gone or not o > 0 or not a > 0 or k*a >= .5*o: continue
            if cap and sum(sector[i] == sector[j] for i in held) >= cap: continue
            if lim is not None:
                b = C[t-1, j] - lim*a
                if L[t, j] > b: continue
                o = min(o, b)
            new += 1; r = max(k*a, .005*o); held[j] = [o, r, o - r, t, t - 1, 1, hold <= 1 or X is not None and bool(X[t, j]), t, C[t, j]]
            if day1 and L[t, j] <= o - r: close(j, t, o - r); late += 1
    z = pd.DataFrame(out, columns=['s', 'a', 'z', 'j', 'e', 'r', 'R']); z['date'] = days[z.a]; return z.sort_values('a', kind='stable').reset_index(drop=True)
