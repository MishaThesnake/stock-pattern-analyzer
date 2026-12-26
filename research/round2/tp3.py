"""The owner's plan, 2026-12-20: three take-profits, a third sold at each, stop to the entry after TP1. 'run' = the last third has no target and leaves by the strategy's own rule.
Same entries as the tested rules. A day that touches both the stop and a target counts the stop first; the breakeven stop works from the day after TP1. Freed slots are not refilled. Years already seen: a comparison, not proof. -> reports/round2_tp3.csv"""
from risky import *
PLANS = [('our rules', ()), ('1R, 2R, 3R', (1, 2, 3)), ('1R, 2R, run', (1, 2, None)), ('1R, 3R, run', (1, 3, None)), ('2R, 3R, 4R', (2, 3, 4)), ('2R, 4R, 6R', (2, 4, 6)), ('2R, 4R, run', (2, 4, None)), ('2R, 3R, run', (2, 3, None)), ('3R, 5R, run', (3, 5, None))]
def one(x, a, z, lo, cl, plan):
    """-> result in R and the daily path of one trade."""
    j = int(x.j); e = O[a, j]; r = max(x.k*A[a-1, j], .005*e); end = z - a; lo, cl = lo.copy(), cl.copy()
    if not plan: return cl[-1], lo, cl, 0
    left, bank, n, be = 1., 0., 0, False; fee = x.cost + b.night*e*(day[a:z+1] - day[a])/r; Lo, Cl = lo.copy(), cl.copy()
    for s in range(end + 1):
        o, h, l = O[a+s, j], H[a+s, j], Lw[a+s, j]; gone = False
        if np.isfinite(o):
            if be and l <= e: bank += left*((min(o, e) - e)/r - fee[s]); left = 0; gone = True
            elif s < end or (x.R > 0 and cl[s] >= (plan[n] or 1e9 if n < 3 else 1e9)):          # on the exit day the exit comes first, unless it is above the target
                while n < 3 and plan[n] is not None and h >= e + plan[n]*r: bank += (1/3)*((max(o, e + plan[n]*r) - e)/r - fee[s]); left = max(0., left - 1/3); n += 1
                if left < 1e-9: gone = True
                be = n > 0 or be
        Lo[s] = bank + left*lo[s]; Cl[s] = bank + left*cl[s]
        if gone: Lo[s] = min(Cl[s], Lo[s]); return Cl[s], Lo[:s+1], Cl[:s+1], n
    return Cl[-1], Lo, Cl, n
def change(t, W, plan):
    out = [one(x, a, z, lo, cl, plan) for x, (a, z, lo, cl) in zip(t.itertuples(), W)]; return np.array([o[0] for o in out]), [(w[0], w[0] + len(o[2]) - 1, o[1], o[2]) for o, w in zip(out, W)], np.array([o[3] for o in out])
if __name__ == '__main__':
    N = len(day); ftmo = F['elig'] & np.isin(F['elig'].columns, list(FT)); rows = []
    for yrs, per in (('2005-2015', SPAN['stock'][0]), ('2016-2026', SPAN['stock'][1])):
        t = book(per, el=ftmo); W = curves(t, N); i0, i1 = b.span(*per); starts = range(i0, i1 - 756, 10)
        for nm, plan in PLANS:
            R, V, n = change(t, W, plan); V = sorted(V, key=lambda v: v[0]); res = {.05: [], .03: []}
            for i in starts:
                L, K, _ = path(V, i, i + 756, 4)
                for d in res:
                    s, k = phase(L*.01, K*.01, .10, d)
                    if s == 'pass': s = 'open' if k + 1 >= 756 else phase(*[v*.01 for v in path(V, i + k + 1, i + 756, 4)[:2]], .06 if d == .03 else .05, d)[0]
                    res[d].append(s)
            f3 = (t.fam == 'F3').to_numpy(); p = lambda d, w: round(100*np.mean([s == w for s in res[d]])); lo, hi = ci(t.assign(R=R)); rows.append(dict(years=yrs, plan=nm, win=round(100*(R > .02).mean()), avg_R=R.mean().round(3), lo=round(lo, 3), hi=round(hi, 3), breakout_win=round(100*(R[f3] > .02).mean()), breakout_R=R[f3].mean().round(3), tp1=round(100*(n >= 1).mean()), tp2=round(100*(n >= 2).mean()), tp3=round(100*(n >= 3).mean()), pass5=p(.05, 'pass'), fail5=p(.05, 'fail'), pass3=p(.03, 'pass'), fail3=p(.03, 'fail')))
    G = pd.DataFrame(rows); G.to_csv('reports/round2_tp3.csv', index=False); pd.set_option('display.width', 250, 'display.max_columns', 30); print(G.to_string(index=False))
