"""$10,000 account, $100 risk per trade, FTMO's shares, signals 2016 to 11 Mar 2026, own data (today's companies). Exits: each rule's own, or only a stop and a 3R target. No compounding."""
import sys; sys.path.insert(0, '.'); sys.argv = ['x', 'n']; exec(open('research/stress/run.py', encoding='utf-8').read().split("if __name__")[0]); import lib, paper_r2 as p, run as r2run
W = lib.panel('stock'); F = prep(W); days = F['close'].index; nm = F['close'].columns; mask = nm.isin(list(p.listed())); A = pd.Timestamp('2016-01-01'); a0 = days.searchsorted(A); b = lib.Bench('stock'); O, H, L, C = (F[k].to_numpy(float) for k in PX); N = px(F)[3]
def sim(S, atr, k, hold, per, slots, leave=None, lim=None, tp=None):
    S = S.to_numpy(float).copy(); S[:a0] = np.nan; S[:, ~mask] = np.nan; score = G['order'](S); held, out = {}, []
    def close(j, t, x): e, r, st, t0, *_ = held.pop(j); out.append((t0, t, j, (x - e - SIDE*(x + e) - NIGHT*e*(N[t] - N[t0]))/r, e/r))
    for t in range(a0 + 1, len(N)):
        late, gone = 0, set()
        for j in list(held):
            q = held[j]
            if C[t, j] != C[t, j]:
                if N[t] - N[q[6]] > 10: close(j, t, q[7])
                continue
            if q[5]: close(j, t, O[t, j]); continue
            if L[t, j] <= q[2]:
                if O[t, j] > q[2]: late += 1; gone.add(j)
                close(j, t, min(O[t, j], q[2])); continue
            if tp and H[t, j] >= q[0] + tp*q[1]:
                if O[t, j] < q[0] + tp*q[1]: late += 1; gone.add(j)
                close(j, t, max(O[t, j], q[0] + tp*q[1])); continue
            q[4] += 1; q[6], q[7] = t, C[t, j]; q[5] = tp is None and (q[4] >= hold or leave is not None and bool(leave[t, j]))
            if t == len(N) - 1: close(j, t, C[t, j])
        new = 0
        for j in score.get(t - 1, ()):
            if new >= per or len(held) + late >= slots: break
            o, a = O[t, j], atr[t-1, j]
            if j in held or j in gone or not o > 0 or not a > 0 or k*a >= .5*o: continue
            if lim is not None:
                x = C[t-1, j] - lim*a
                if L[t, j] > x: continue
                o = min(o, x)
            new += 1; r = max(k*a, .005*o); held[j] = [o, r, o - r, t, 1, tp is None and leave is not None and bool(leave[t, j]), t, C[t, j]]
            if L[t, j] <= o - r: close(j, t, o - r); late += 1
    return pd.DataFrame(out, columns=['a', 'z', 'j', 'R', 'lev'])
SIDE, NIGHT = G['SIDE'], G['NIGHT']; J = {}
for n in NAMES: s, leave, atr, kw = rule(F, n, *MID[n]); J[n] = (s, atr, dict(kw, leave=None if leave is None else leave.to_numpy(bool)))
for f, n in (('F8', 'SMOOTH'), ('F3', 'BREAK')):
    sc, kw = r2run.rule(b.F, f, p.CFG[f]); sc = sc.reindex(columns=nm); lv = (C < b.F[kw['ma']].reindex(columns=nm).to_numpy(float)) if 'ma' in kw else None; J[n] = (sc, F['atr'].to_numpy(float), dict(k=kw['k'], hold=kw.get('hold', 10**6), per=kw.get('per', 3), slots=kw.get('slots', 8), leave=lv))
yrs = (days[-1] - A).days/365.25
for tp in (None, 3):
    T = {n: sim(s, atr, **kw, tp=tp) for n, (s, atr, kw) in J.items()}; print('\nEXITS:', '3R target or stop only' if tp else "each rule's own")
    for n, t in T.items(): print(f'  {n:7s} {len(t):4d} trades, {len(t)/yrs/52:.2f}/wk, win {100*(t.R > 0).mean():.0f}%, R {t.R.mean():+.3f}, held {np.median(t.z - t.a):.0f} days, 2016-20 {t.R[days[t.a] < "2021"].mean():+.2f}, 2021-26 {t.R[days[t.a] >= "2021"].mean():+.2f}')
    for lab, g in (('best 3', ['RSI2', 'DIP', 'STOCH']), ('all 7', list(T))):
        t = pd.concat([T[x] for x in g]); m = t.groupby(days[t.z].to_period('M')).R.sum().reindex(pd.period_range(A, days[-1], freq='M'), fill_value=0)*100; y = m.groupby(m.index.year).sum(); d = t.groupby('z').R.sum().sort_index().cumsum()*100; dd = (d - np.maximum(d.cummax(), 0)).min()
        r = np.random.default_rng(7); v = m.to_numpy(); q = np.array([np.concatenate([v[i:i+3] for i in r.integers(0, len(v) - 2, 4)]).sum() for _ in range(10000)]); op = np.array([((t.a <= i) & (t.z > i)).sum() for i in range(a0, len(days))]); lev = np.array([t.lev[(t.a <= i) & (t.z > i)].sum()*100 for i in range(a0, len(days), 5)])
        print(f'  == {lab}: {len(t)/yrs/52:.1f}/wk, R {t.R.mean():+.3f}, win {100*(t.R > 0).mean():.0f}% | per week ${t.R.sum()*100/yrs/52:.0f}, month ${m.mean():.0f}, year ${t.R.sum()*100/yrs:.0f} | year range 10/50/90%: {np.percentile(q, [10, 50, 90]).round(0)} losing years {100*(q < 0).mean():.0f}% | worst drop ${dd:.0f} | losing months {100*(m < 0).mean():.0f}% | open: median {np.median(op):.0f}, 95% {np.percentile(op, 95):.0f}, max {op.max()} | money in shares 95% ${np.percentile(lev, 95):,.0f}')
        print('    by year', y.round(0).astype(int).to_dict())
print('\nCHECKS')
el = F['elig'].to_numpy(bool); up = el & (F['close'] > F['ma200']).to_numpy(bool) & F['mok'].to_numpy(bool)[:, None]; full = mask.copy(); at = F['atr'].to_numpy(float)
def rnd(seed, pool, per_day): g = np.random.default_rng(seed); S = np.where(pool & (g.random(pool.shape) < per_day), g.random(pool.shape), np.nan); return pd.DataFrame(S, days, nm)
real = {}
for lab, mk in (("FTMO's list of today", full), ('50 most traded at that date', np.ones(len(nm), bool))):
    mask = mk; r = [sim(rnd(i, up, .02), at, 2.5, 10**6, 3, 8, tp=3) for i in range(20)]; w = pd.concat([sim(J[n][0], J[n][1], **J[n][2], tp=3) for n in ('RSI2', 'DIP', 'STOCH')]); own = pd.concat([sim(J[n][0], J[n][1], **J[n][2]) for n in ('RSI2', 'DIP', 'STOCH')])
    print(f'  {lab}: 3R target, random strong-market buys {np.mean([x.R.mean() for x in r]):+.3f}R (runs {min(x.R.mean() for x in r):+.2f} to {max(x.R.mean() for x in r):+.2f}), best 3 {w.R.mean():+.3f}R | own exits best 3 {own.R.mean():+.3f}R')
mask = full
for tp in (None, 3):
    for lab, g in (('best 3', ('RSI2', 'DIP', 'STOCH')), ('all 7', tuple(J))):
        t = pd.concat([sim(J[n][0], J[n][1], **J[n][2], tp=tp) for n in g]); d = (t.groupby('z').R.sum()*100).reindex(range(a0, len(days)), fill_value=0).to_numpy(); res = []
        for i in range(0, len(d) - 252, 5):
            c = np.cumsum(d[i:]); u, l = np.flatnonzero(c >= 1000), np.flatnonzero((c <= -1000) | (d[i:] <= -500)); u, l = (x[0] if len(x) else 10**9 for x in (u, l)); res.append((u < l, l < u and l < 10**9, min(u, l)))
        res = np.array(res, float); print(f"  FTMO step 1 ($1,000 up before $1,000 down or a $500 day), {'3R' if tp else 'own exits'}, {lab}: passed {100*res[:, 0].mean():.0f}%, failed {100*res[:, 1].mean():.0f}%, median {np.median(res[:, 2])/21:.0f} months")
