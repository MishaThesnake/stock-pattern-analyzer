"""Limit on open trades, terms in PROTOCOL_limits.md."""
import sys, os; sys.path.insert(0, '.'); sys.argv = ['x', 'n']; exec(open('research/stress/run.py', encoding='utf-8').read().split("if __name__")[0])
BEST = ('RSI2', 'DIP', 'STOCH'); CAPS = (2, 3, 4, 5, 6, 8, 10, 12, 99); SIDE, NIGHT = G['SIDE'], G['NIGHT']
def setup():
    global F, days, nm, O, H, L, C, N, J, listed; import lib, paper_r2; F = prep(lib.panel('stock')); days = F['close'].index; nm = F['close'].columns; O, H, L, C = (F[k].to_numpy(float) for k in PX); N = px(F)[3]; listed = nm.isin(list(paper_r2.listed())); J = {}
    for n in BEST: s, lv, at, kw = rule(F, n, *MID[n]); J[n] = (s.to_numpy(float), None if lv is None else lv.to_numpy(bool), at, kw)
def account(cap, a, z, mask=None, only=BEST, free_share=False, first=None):
    """trades and, per day, the value at the close and at the worst point, in R."""
    a, z = days.searchsorted(pd.Timestamp(a)), days.searchsorted(pd.Timestamp(z)); held, out = {}, []; cash = 0.; val, worst = np.zeros(len(N)), np.zeros(len(N)); size = np.zeros(len(N), int); raw = F['raw'].to_numpy(float) if first is None else first
    R = lambda q, x, t: (x - q[0] - SIDE*(x + q[0]) - NIGHT*q[0]*(N[t] - N[q[3]]))/q[1]
    for t in range(a + 1, len(N)):
        if t > z and not held: val[t:] = worst[t:] = cash; break
        late, gone, start = {}, set(), cash; dead = []          # late: places freed only after the open
        for k in list(held):
            n, j = k; q = held[k]; kw = J[n][3]
            if C[t, j] != C[t, j]:
                if N[t] - N[q[6]] > 10: x = R(q, q[7], t); cash += x; out.append((n, j, q[3], t, x)); held.pop(k)
                continue
            if q[5]: x = R(q, O[t, j], t); cash += x; out.append((n, j, q[3], t, x)); held.pop(k)
            elif L[t, j] <= q[2]:
                if O[t, j] > q[2]: late[n] = late.get(n, 0) + 1; gone.add((n, j)); dead.append(j)
                x = R(q, min(O[t, j], q[2]), t); cash += x; out.append((n, j, q[3], t, x)); held.pop(k)
            else: q[4] += 1; q[6], q[7] = t, C[t, j]; q[5] = q[4] >= kw['hold'] or J[n][1] is not None and bool(J[n][1][t, j])
        if t <= z:
            S = [(-raw[t-1, j], i, n, j) for i, n in enumerate(only) for j in np.flatnonzero(np.isfinite(J[n][0][t-1])) if mask is None or mask[j]]; new = {}
            for _, _, n, j in sorted(S):
                s, lv, at, kw = J[n]; mine = sum(k[0] == n for k in held) + late.get(n, 0)
                if new.get(n, 0) >= kw['per'] or mine >= kw['slots'] or len(held) + sum(late.values()) >= cap: continue
                o, A = O[t, j], at[t-1, j]
                if (n, j) in held or (n, j) in gone or not o > 0 or not A > 0 or kw['k']*A >= .5*o: continue
                if not free_share and (any(k[1] == j for k in held) or j in dead): continue
                if kw['lim'] is not None:
                    x = C[t-1, j] - kw['lim']*A
                    if L[t, j] > x: continue
                    o = min(o, x)
                r = max(kw['k']*A, .005*o); new[n] = new.get(n, 0) + 1; q = [o, r, o - r, t, 1, kw['hold'] <= 1 or lv is not None and bool(lv[t, j]), t, C[t, j]]
                if L[t, j] <= o - r: x = R(q, o - r, t); cash += x; out.append((n, j, t, t, x)); late[n] = late.get(n, 0) + 1; dead.append(j)
                else: held[(n, j)] = q
        val[t] = cash + sum(R(q, q[7], t) for q in held.values()); low = cash + sum(R(q, L[t, k[1]] if L[t, k[1]] == L[t, k[1]] else q[7], t) for k, q in held.items()); worst[t] = min(low, val[t]); size[t] = len(held)
    e = min(z, len(N) - 1); return pd.DataFrame(out, columns=['n', 'j', 'a', 'z', 'R']), val[a:e+1], worst[a:e+1], size[a:e+1]
def step(v, w, i, target, risk):
    """from close i: (result, day) with target and limits in % of the start"""
    x, y = (v[i+1:] - v[i])*risk, (w[i+1:] - v[i])*risk; prev = np.r_[0., x[:-1]]; up = np.flatnonzero(x >= target); bad = np.flatnonzero((y <= -10) | (y - prev <= -5)); u = up[0] if len(up) else 10**9; b = bad[0] if len(bad) else 10**9
    return (None, 0) if u == b == 10**9 else (1, i + 1 + u) if u < b else (0, i + 1 + b)
def ftmo(v, w, risk):
    one, two, t, un = [], [], [], 0
    for i in range(0, len(v) - 1, 5):
        r, d = step(v, w, i, 10, risk)
        if r is None: un += 1; continue
        if r == 0: one.append(0); two.append(0); continue
        r2, d2 = step(v, w, d, 5, risk)
        if r2 is None: un += 1; continue
        one.append(1); two.append(r2); t += [d2 - i] if r2 else []
    return 100*np.mean(one), 100*np.mean(two), np.median(t)/21 if t else np.nan, un
def job(x):
    lab, a, z, ft, cap = x; T, v, w, s = account(cap, a, z, listed if ft else None); y = len(v)/252; r = dict(data=lab, cap='none' if cap == 99 else cap, trades=len(T), per_week=len(T)/y/52, win=100*(T.R > 0).mean(), R=T.R.mean(), R_year=T.R.sum()/y, drop=(w - np.maximum.accumulate(v)).min(), worst_day=(w[1:] - v[:-1]).min(), most_open=s.max())
    for k in (1, 1.5): r |= dict(zip((f'step1_{k}', f'both_{k}', f'months_{k}', f'unfinished_{k}'), ftmo(v, w, k)))
    return r
PER = (('top50 2005-15', '2005-02-01', '2015-12-31', False), ('top50 2016-26', '2016-01-01', '2026-03-11', False), ('FTMO 2016-26', '2016-01-01', '2026-03-11', True))
if __name__ == '__main__':
    if len(sys.argv) and os.environ.get('CHECK'):          # each rule alone, no shared limit, must equal the tested simulator
        setup()
        for n in BEST:
            t, v, w, s = account(99, '2005-02-01', '2026-03-11', None, (n,), True); u = one(F, n, *MID[n]); print(n, len(t), len(u), round(t.R.mean(), 4), round(u.R.mean(), 4))
        t, v, w, s = account(5, '2016-01-01', '2026-03-11'); print('cap 5: most open', s.max(), '| cash equals sum of trades', bool(abs(v[-1] - t.R.sum()) < 3)); x = t.sort_values('a'); print('same share twice at once', any(((g.a.to_numpy()[1:] < g.z.to_numpy()[:-1])).any() for _, g in x.groupby('j')))
        sys.exit()
    with Pool(9, setup) as p: D = pd.DataFrame(p.map(job, [(*q, c) for q in PER for c in CAPS], chunksize=1))
    D.to_csv('research/stress/limits.csv', index=False); pd.set_option('display.width', 250); print(D.round(2).to_string(index=False))
