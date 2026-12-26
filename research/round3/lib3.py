"""Round 3 bench: round 2's simulator with a direction, so short trades and index trades use the same fill rules."""
import sys; sys.path[:0] = ['.', 'research/round2', 'research/round3']
import numpy as np, pandas as pd
from numba import njit
import lib
from lib import Bench, feats, panel, ci, line, T

@njit(cache=True)
def sim3(O, H, L, C, A, X, score, day, a, z, k, hold, per, slots, side, night, d):
    """d: 1 buys, -1 shorts. X: leave when the close is beyond it, against the trade. Otherwise as lib.sim, without trailing stops."""
    n = O.shape[1]; out = []; on = np.zeros(n, np.bool_); e = np.zeros(n); r = np.zeros(n); t0 = np.zeros(n, np.int64); bars = np.zeros(n, np.int64); leave = np.zeros(n, np.bool_); last = np.zeros(n); ld = np.zeros(n, np.int64); gone = np.zeros(n, np.bool_); cnt = 0
    def rec(j, t, px): q = side*(e[j] + px)/r[j]; return (float(t0[j]), float(t), float(j), d*(px - e[j])/r[j] - q - night*e[j]*(day[t] - day[t0[j]])/r[j], q)
    for t in range(a + 1, len(day)):
        if cnt == 0 and t > z + 1: break
        late = 0; gone[:] = False
        for j in range(n):
            if not on[j]: continue
            if np.isnan(C[t, j]):
                if day[t] - day[ld[j]] > 10 or t == len(day) - 1: out.append(rec(j, t, last[j])); on[j] = False; cnt -= 1
                continue
            st = e[j] - d*r[j]; worst = L[t, j] if d > 0 else H[t, j]; px = -1.
            if leave[j]: px = O[t, j]
            elif d*(worst - st) <= 0:
                px = O[t, j] if d*(O[t, j] - st) <= 0 else st
                if d*(O[t, j] - st) > 0: late += 1; gone[j] = True
            if px >= 0: out.append(rec(j, t, px)); on[j] = False; cnt -= 1; continue
            bars[j] += 1; last[j] = C[t, j]; ld[j] = t
            if d*(C[t, j] - X[t, j]) < 0 or bars[j] >= hold: leave[j] = True
            if t == len(day) - 1: out.append(rec(j, t, C[t, j])); on[j] = False; cnt -= 1
        if t - 1 > z: continue
        s = score[t - 1]; new = 0
        for j in np.argsort(-s):
            if s[j] != s[j] or new >= per or cnt + late >= slots: break
            if on[j] or gone[j] or not (O[t, j] > 0) or not (A[t-1, j] > 0) or k*A[t-1, j] >= .5*O[t, j]: continue
            new += 1; e[j] = O[t, j]; r[j] = max(k*A[t-1, j], .005*O[t, j]); t0[j] = t; on[j] = True; leave[j] = False; bars[j] = 1; last[j] = C[t, j]; ld[j] = t; cnt += 1; st = e[j] - d*r[j]; worst = L[t, j] if d > 0 else H[t, j]
            if d*(worst - st) <= 0: out.append(rec(j, t, st)); on[j] = False; cnt -= 1; late += 1
            elif d*(C[t, j] - X[t, j]) < 0 or bars[j] >= hold: leave[j] = True
    return out

class Bench3(Bench):
    """kind 'stock' or 'mid' as before; or give a panel W with its costs (side %, night %)."""
    def __init__(s, kind, W=None, cost=None):
        if W is None: super().__init__(kind); return
        s.kind = kind; s.F = F = feats(W, kind); s.days = F['close'].index; s.day = s.days.values.astype('datetime64[D]').astype(np.int64); s.names = F['close'].columns; s.np = [np.ascontiguousarray(F[k].to_numpy(float)) for k in ('open', 'high', 'low', 'close', 'atr')]; s.off = np.full(F['close'].shape, np.nan); s.el = F['elig'].to_numpy(); s.side, s.night = (x/100 for x in cost)
    def run(s, score, a, z, k, hold=10**6, ma=None, per=3, slots=8, d=1, night=None, trail=0.):
        i, j = s.span(a, z); x = s.off if ma is None else np.ascontiguousarray((s.F[ma] if isinstance(ma, str) else ma).to_numpy(float)); sc = np.ascontiguousarray(score.to_numpy(float) if hasattr(score, 'to_numpy') else score)
        t = pd.DataFrame(sim3(*s.np, x, sc, s.day, i, j, float(k), hold, per, slots, s.side, s.night if night is None else night/100, d), columns=['t0', 't1', 'j', 'R', 'cost']); t['entry_date'], t['exit_date'], t['sym'] = s.days[t.t0.astype(int)], s.days[t.t1.astype(int)], s.names[t.j.astype(int)]; return t.sort_values('t0', kind='stable').reset_index(drop=True)
