"""The owner's idea, 2026-12-20: when a trade reaches its first target, move the stop to the entry and let it run (with or without selling half there).
Same entries as the tested rules. The target counts when the day's high reaches it; the new stop works from the next day. A slot freed early is not refilled. Years already seen, so this is a comparison, not proof. -> reports/round2_breakeven.csv"""
from risky import *
def change(t, W, be, half):
    """Trades and daily paths with the stop at the entry after +be R."""
    R, V, hit, cut = [], [], 0, 0
    for x, (a, z, lo, cl) in zip(t.itertuples(), W):
        j = int(x.j); e = O[a, j]; r = max(x.k*A[a-1, j], .005*e); lo, cl = lo.copy(), cl.copy(); up = np.flatnonzero(H[a:z+1, j] >= e + be*r); end = len(cl) - 1; raw = None
        if len(up) and not (up[0] == end and x.R < be):          # on the last day the exit comes first, unless it closed above the target
            hit += 1; q = up[0]; fee = x.cost + b.night*e*(day[a:z+1] - day[a])/r; L_ = Lw[a:z+1, j]; down = np.flatnonzero(L_[q+1:] <= e)
            if len(down) and q + 1 + down[0] <= end: s = q + 1 + down[0]; px = min(O[a+s, j], e); now = (px - e)/r - fee[s]; cut += 1; lo, cl = lo[:s+1], cl[:s+1]; cl[s] = now; lo[s] = min(lo[s], now) if px < e else now
            if half: lo[q+1:] = .5*lo[q+1:] + .5*(be - fee[q]); cl[q:] = .5*cl[q:] + .5*(be - fee[q])
        R.append(cl[-1]); V.append((a, a + len(cl) - 1, lo, cl))
    return np.array(R), V, hit/len(t), cut/len(t)
if __name__ == '__main__':
    N = len(day); ftmo = F['elig'] & np.isin(F['elig'].columns, list(FT)); rows = []
    for yrs, per in (('2005-2015', SPAN['stock'][0]), ('2016-2026', SPAN['stock'][1])):
        t = book(per, el=ftmo); W = curves(t, N); i0, i1 = b.span(*per); starts = range(i0, i1 - 756, 10)
        for nm, be, half in [('our rules', 1e9, False)] + [(f'breakeven at +{k}R' + (', sell half' if h else ''), k, h) for h in (False, True) for k in (1, 2, 3)]:
            R, V, hit, cut = change(t, W, be, half); V = sorted(V, key=lambda v: v[0]); res = {.05: [], .03: []}
            for i in starts:
                L, K, _ = path(V, i, i + 756, 4)
                for d in res:
                    s, k = phase(L*.01, K*.01, .10, d)
                    if s == 'pass': s = 'open' if k + 1 >= 756 else phase(*[v*.01 for v in path(V, i + k + 1, i + 756, 4)[:2]], .06 if d == .03 else .05, d)[0]
                    res[d].append(s)
            f3 = (t.fam == 'F3').to_numpy(); u = t.assign(R=R); p = lambda d, w: round(100*np.mean([s == w for s in res[d]])); rows.append(dict(years=yrs, rule=nm, trades=len(R), win=round(100*(R > .02).mean()), avg_R=R.mean().round(3), lo=round(ci(u)[0], 3), hi=round(ci(u)[1], 3), breakout_R=R[f3].mean().round(3), reached=round(100*hit), stopped_at_entry=round(100*cut), pass5=p(.05, 'pass'), fail5=p(.05, 'fail'), pass3=p(.03, 'pass'), fail3=p(.03, 'fail')))
    G = pd.DataFrame(rows); G.to_csv('reports/round2_breakeven.csv', index=False); pd.set_option('display.width', 250, 'display.max_columns', 30); print(G.to_string(index=False))
