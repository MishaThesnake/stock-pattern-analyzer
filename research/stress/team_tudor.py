"""Does the 70%-win exit help or hurt passing FTMO? Same method as night15.py; the 5-place account and the daily marks also know the partial sale and the moved stop."""
import time; T00 = time.time()
s = open('research/stress/night11.py', encoding='utf-8').read(); exec(s[:s.index("T, *_ = full()")])
import paper_r2; mask = F['close'].columns.isin(list(paper_r2.listed()))
w7 = open('research/stress/win70.py', encoding='utf-8').read(); exec(w7[w7.index("@njit(cache=False)"):w7.index("VAR = ")])
START, END = '2005-02-01', '2026-03-11'; DIPV, PULV = (.3, 2/3, 3.), (.3, 2/3, 0.)

def acct70(only, var, cap=5, a=START, z=END, mask=None):
    """base_account() with a partial sale. Gives trades and, per trade and day: value at the close, at the low, cash already banked, share already sold."""
    a, z = days.searchsorted(pd.Timestamp(a)), days.searchsorted(pd.Timestamp(z)); held, out = {}, []; raw = F['raw'].to_numpy(float); opened = 0
    def val(q, x, t): return (x - q['o'] - SIDE*(x + q['o']) - NIGHT*q['o']*(N[t] - N[q['a']]))/q['r']
    def mark(q, t, c, l): v = q['bank'] + q['left']*val(q, c, t); q['V'].append(v); q['W'].append(min(v, l)); q['Q'].append(q['bank']); q['K'].append(1 - q['left'])
    def shut(k, q, x, t): R = q['bank'] + q['left']*val(q, x, t); q['V'].append(R); q['W'].append(R); q['Q'].append(R); q['K'].append(1.); out.append((k[0], k[1], q['a'], t, R, q['left'] < 1, q['V'], q['W'], q['Q'], q['K'])); held.pop(k, None)
    def day(k, q, t):
        """a day that did not end the trade: target, marks, trailing stop, planned exit"""
        n, j = k; v = var.get(n); kw = J[n][3]; first = t == q['a']; low = q['bank'] + q['left']*val(q, L[t, j], t)
        if v and q['left'] == 1. and not (first and kw['lim'] is not None) and H[t, j] >= q['o'] + v[0]*q['r']:
            p = max(q['o'] + v[0]*q['r'], O[t, j]); q['bank'] = v[1]*val(q, p, t); q['left'] = 1 - v[1]; q['stop'] = q['o']
            if O[t, j] >= q['o'] + v[0]*q['r']: low = q['bank'] + q['left']*val(q, L[t, j], t)       # sold at the open, so before the low; otherwise the whole position is assumed open at the low
        q['bars'] += 1; q['ld'] = t; q['last'] = C[t, j]; q['top'] = max(q['top'], C[t, j]); mark(q, t, C[t, j], low)
        if q['left'] == 1.: q['go'] = q['bars'] >= kw['hold'] or J[n][1] is not None and bool(J[n][1][t, j])
        else:
            if v[2] > 0: q['stop'] = max(q['stop'], q['top'] - v[2]*q['atr'])
            q['go'] = q['bars'] >= 60
    for t in range(a + 1, len(N)):
        if t > z and not held: break
        late, gone, new = {}, set(), {}; dead = []
        for k in list(held):
            n, j = k; q = held[k]
            if C[t, j] != C[t, j]:
                if N[t] - N[q['ld']] > 10: shut(k, q, q['last'], t)
                else: mark(q, t, q['last'], 9e9)
                continue
            if q['go']: shut(k, q, O[t, j], t)
            elif L[t, j] <= q['stop']:
                if O[t, j] > q['stop']: late[n] = late.get(n, 0) + 1; gone.add(k); dead.append(j)
                shut(k, q, min(O[t, j], q['stop']), t)
            else: day(k, q, t)
        if t > z: continue
        S = [(-raw[t-1, j], i, n, j) for i, n in enumerate(only) for j in np.flatnonzero(np.isfinite(J[n][0][t-1])) if mask is None or mask[j]]
        for _, _, n, j in sorted(S):
            sg, lv, at, kw = J[n]; mine = sum(k[0] == n for k in held) + late.get(n, 0)
            if new.get(n, 0) >= kw['per'] or mine >= kw['slots'] or len(held) + sum(late.values()) >= cap: continue
            o, A = O[t, j], at[t-1, j]
            if (n, j) in held or (n, j) in gone or not o > 0 or not A > 0 or kw['k']*A >= .5*o: continue
            if any(k[1] == j for k in held) or j in dead: continue
            if kw['lim'] is not None:
                x = C[t-1, j] - kw['lim']*A
                if L[t, j] > x: continue
                o = min(o, x)
            r = max(kw['k']*A, .005*o); new[n] = new.get(n, 0) + 1; q = dict(o=o, r=r, stop=o - r, a=t, atr=A, left=1., bank=0., bars=0, go=False, ld=t, last=o, top=o, V=[], W=[], Q=[], K=[])
            if L[t, j] <= o - r: shut((n, j), q, o - r, t); late[n] = late.get(n, 0) + 1; dead.append(j)
            else: held[(n, j)] = q; day((n, j), q, t)
    out.sort(key=lambda x: x[2]); T = pd.DataFrame([x[:6] for x in out], columns=['n', 'j', 'a', 'z', 'R', 'part']); cat = lambda i: np.concatenate([np.array(x[i], float) for x in out])
    return T, (T.a.to_numpy(np.int64), T.z.to_numpy(np.int64), cat(6), cat(7), np.r_[0, np.cumsum([len(x[6]) for x in out])], cat(8), cat(9)), len(held)

@njit
def lay7(A, Z, V, W, S, Q, K, first, last, pick, B, risk, shift, live, t0, start, base, low, bal):
    n = 0; T = len(base); base[start:] = 0.; low[start:] = 0.; bal[start:] = 0.
    for q in range(len(pick)):
        for g in range(first[pick[q]], last[pick[q]]): live[n] = g; t0[n] = q*126 + (A[g] - B[pick[q]]); n += 1
    for i in range(n):
        if t0[i] < start: continue
        g = live[i]; m = Z[g] - A[g]
        for t in range(t0[i], T):
            u = min(t - t0[i], m); c = shift*(u + 1)/(m + 1); p = S[g] + u
            base[t] += risk*(V[p] - c); low[t] += risk*((W[p] if t - t0[i] < m else V[S[g] + m]) - c); bal[t] += risk*(Q[p] - shift*K[p])
@njit
def run7(A, Z, V, W, S, Q, K, first, last, P, B, risk, shift, day, tgt2):
    N_ = len(P); out = np.zeros(N_); T = 126*P.shape[1]; live = np.empty(4000, np.int64); t0 = np.empty(4000, np.int64); base = np.zeros(T); low = np.zeros(T); bal = np.zeros(T)
    for k in range(N_):
        start = 0; step = 1; target = 10.; res = -1
        while start < T:
            lay7(A, Z, V, W, S, Q, K, first, last, P[k], B, risk, shift, live, t0, start, base, low, bal); prev = 0.; done = -1
            for t in range(start, T):
                if low[t] <= -10 or low[t] - prev <= -day: res = 0; break
                if base[t] >= target: done = t; break
                prev = bal[t]
            if res == 0 or done < 0: break
            if step == 2: res = 1; break
            step = 2; start = done + 1; target = tgt2
        out[k] = res
    return out
def curve(T, M):
    """whole-period account in R: value at the close and at the low"""
    A, Z, V, W, S = M[:5]; v = np.zeros(len(N)); w = np.zeros(len(N))
    for g in range(len(A)): v[A[g]:Z[g]+1] += V[S[g]:S[g+1]]; w[A[g]:Z[g]+1] += W[S[g]:S[g+1]]; v[Z[g]+1:] += V[S[g+1]-1]; w[Z[g]+1:] += V[S[g+1]-1]
    return v[a0:], w[a0:]
OPT = (('a DIP+STOCH, 70% exits', ('DIP', 'STOCH'), dict(DIP=DIPV, STOCH=PULV)), ('b DIP+STOCH, own exits', ('DIP', 'STOCH'), {}), ('c best three, own exits', ('RSI2', 'DIP', 'STOCH'), {}), ('d best three, DIP+STOCH 70%', ('RSI2', 'DIP', 'STOCH'), dict(DIP=DIPV, STOCH=PULV)))
def spans(M): return np.searchsorted(M[0], B), np.searchsorted(M[0], B + 126)
if __name__ == '__main__':
    yrs = 21.1; D = {}
    for lab, only, var in OPT:
        T, M, left = acct70(only, var, mask=mask); f, l = spans(M); m = T.R.mean()
        # checks
        LV0 = np.zeros(C.shape, bool); gap = 0.
        for n in only:
            t = T[T.n == n]; sg, lv, at, kw = J[n]; v = var.get(n) or (0., 0., 0.); R, ZZ, _ = sim((t.a - 1).to_numpy(np.int64), t.j.to_numpy(np.int64), O, H, L, C, N, at, LV0 if lv is None else lv, float(kw['k']), float(kw['lim'] or 0), kw['hold'], v[0], v[1], v[2], False, n in var); gap = max(gap, np.abs(R - t.R).max(), np.abs(ZZ - t.z).max())
        note = f'every trade vs win70 sim, worst gap {gap:.1e}'
        if not var:
            T1, *_ = base_account(5, START, END, mask, only=only); M1 = marks(T1); x = np.array([(run_(*M1, *spans(M1), P0, B, .75, 0., 5., 5., True, False)[:, 0] == q).mean()*100 for q in (1, 0)]); y = run7(*M, f, l, P0, B, .75, 0., 5., 5.)
            note += f' | old account: same trades {len(T1) == len(T) and np.allclose(np.sort(T1.R), np.sort(T.R))}, marks gap {max(np.abs(np.sort(M1[2]) - np.sort(M[2])).max(), np.abs(np.sort(M1[3]) - np.sort(M[3])).max()):.1e}, old odds {x[0]:.1f}/{x[1]:.1f}, mine {100*(y == 1).mean():.1f}/{100*(y == 0).mean():.1f}'
        v, w = curve(T, M); pk = np.maximum.accumulate(np.maximum(v, 0)); r = (T.sort_values('z').R <= 0).to_numpy(); run = c = 0
        for q in r: c = c + 1 if q else 0; run = max(run, c)
        y = days[T.a].year; wd = (w[1:] - v[:-1]).min()
        print(f'\n{lab}: {len(T)} trades, {len(T)/yrs/52.18:.2f} a week, {100*(T.R > 0).mean():.1f}% wins, {m:+.3f}R ({T.R[y <= 2015].mean():+.3f}/{T.R[y > 2015].mean():+.3f}), {T.R.sum()/yrs:+.1f}R a year, sd {T.R.std():.2f}, held {(T.z - T.a).mean():.0f} days, still open at the end {left}\n   {note}')
        print(f'   losing run {run} | deepest fall {(v - pk).min():.1f}R at closes, {(w - pk).min():.1f}R at lows | worst day {wd:.1f}R')
        for k in (.5, .75, 1.):
            o = [run7(*M, f, l, P0, B, k, (1 - e)*m, 5., 5.) for e in (1, .75)]; print(f'   {k}%: ' + ' | '.join(f'edge {e}: {100*(q == 1).mean():.0f}/{100*(q == 0).mean():.0f}/{100*(q == -1).mean():.0f}' for e, q in zip((100, 75), o)) + f' | fall {k*(v - pk).min():.1f}% closes, {k*(w - pk).min():.1f}% lows, worst day {k*wd:.1f}%', flush=True)
        D[lab[0]] = np.array([[100*(q == 1).mean(), 100*(q == 0).mean()] for q in (run7(*M, f, l, x, B, .75, 0., 5., 5.) for x in OUT)]); print(f'   80% range at 0.75%: pass {np.percentile(D[lab[0]][:,0],10):.0f}-{np.percentile(D[lab[0]][:,0],90):.0f}, fail {np.percentile(D[lab[0]][:,1],10):.0f}-{np.percentile(D[lab[0]][:,1],90):.0f} | {time.time()-T00:.0f}s', flush=True)
    for x, y in (('a', 'b'), ('d', 'c'), ('a', 'c')): print(f'{x} passes more than {y} in {100*(D[x][:,0] > D[y][:,0]).mean():.0f}% of redraws, fails less in {100*(D[x][:,1] < D[y][:,1]).mean():.0f}%')
