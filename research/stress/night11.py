"""Night study parts Q and R, terms in PROTOCOL_night.md."""
import sys; from numba import njit; import numpy as np
s9 = open('research/stress/night9.py', encoding='utf-8').read(); sys.argv = ['x', 'O']; exec(s9[:s9.index("def alike(")]); HOOK = lambda *q: False
@njit
def lay(A, Z, V, W, S, first, last, pick, B, risk, shift, live, t0, start, base, low, bal):
    n = 0; T = len(base); base[start:] = 0.; low[start:] = 0.; bal[start:] = 0.
    for q in range(len(pick)):
        for g in range(first[pick[q]], last[pick[q]]): live[n] = g; t0[n] = q*126 + (A[g] - B[pick[q]]); n += 1
    for i in range(n):
        if t0[i] < start: continue
        g = live[i]; m = Z[g] - A[g]
        for t in range(t0[i], T):
            u = min(t - t0[i], m); c = shift*(u + 1)/(m + 1)
            base[t] += risk*(V[S[g] + u] - c); low[t] += risk*((W[S[g] + u] if t - t0[i] < m else V[S[g] + m]) - c)
            if t - t0[i] >= m: bal[t] += risk*(V[S[g] + m] - shift)
@njit
def run_(A, Z, V, W, S, first, last, P, B, risk, shift, day, tgt2, balance, funded):
    N_ = len(P); out = np.zeros((N_, 3)); T = 252 if funded else 126*P.shape[1]; live = np.empty(4000, np.int64); t0 = np.empty(4000, np.int64); base = np.zeros(T); low = np.zeros(T); bal = np.zeros(T)
    for k in range(N_):
        pick = P[k][:2] if funded else P[k]; start = 0; step = 1; target = 10.; res = -1; paid = 0.
        while start < T:
            lay(A, Z, V, W, S, first, last, pick, B, risk, shift, live, t0, start, base, low, bal); prev = 0.; done = -1
            for t in range(start, T):
                if low[t] <= -10 or low[t] - prev <= -day: res = 0; break
                if funded:
                    if (t + 1) % 21 == 0 and base[t] > 0: paid += .8*base[t]; done = t; break
                elif base[t] >= target: done = t; break
                prev = bal[t] if balance else base[t]
            if res == 0 or done < 0: break
            if not funded and step == 2: res = 1; break
            step = 2; start = done + 1; target = tgt2
        out[k, 0] = res; out[k, 1] = paid; out[k, 2] = start
    return out
T, *_ = full(); M = marks(T); f, l = np.searchsorted(M[0], B), np.searchsorted(M[0], B + 126); mean = T.R.mean()
def odds(risk, e, day, t2, balance): o = run_(*M, f, l, P0, B, risk, (1 - e)*mean, float(day), float(t2), balance, False)[:, 0]; return f'{100*(o == 1).mean():.0f}/{100*(o == 0).mean():.0f}'
print('check against the old simulator, 0.75%:', odds(.75, 1, 5, 5, False), 'old was 53/17')
for name, day, t2 in (('OLD TERMS 5% daily', 5, 5), ('NEW SWING 3% daily, 6% second target', 3, 6)):
    print(name, '| passed/failed at edge 100, 75, 50, 0%')
    for r in (.4, .5, .6, .75, 1.): print(f'  {r}%:', ' | '.join(odds(r, e, day, t2, True) for e in (1, .75, .5, 0)), flush=True)
print('FUNDED, 12 months: breached | breached before any payout | paid on average, median (% of account)')
for day in (5, 3):
    for r in (.4, .5, .75):
        for e in (1, .75, 0): o = run_(*M, f, l, P0, B, r, (1 - e)*mean, float(day), 5., True, True); x = o[:, 0] == 0; print(f'  daily {day}%, risk {r}%, edge {100*e:.0f}%: {100*x.mean():.0f}% | {100*(x & (o[:,1] == 0)).mean():.0f}% | {o[:,1].mean():.1f}%, {np.median(o[:,1]):.1f}%', flush=True)
