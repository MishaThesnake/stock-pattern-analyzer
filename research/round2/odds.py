"""F1+F3+F4+F8 in one account: results and FTMO 2-Step odds. Uses the whole 50-stock group, not today's FTMO list. Open trades are marked daily; every low of the day is assumed to happen at once."""
from run import *
import ast
S = pd.read_csv('reports/round2_summary.csv').set_index('fam'); b = Bench('stock'); F = b.F; FAM = ['F1', 'F3', 'F4', 'F8']; O, H, Lw, C, A = b.np; day = b.day
def book(per, fams=FAM, el=None):
    X = []
    for f in fams: sc, kw = rule(F, f, ast.literal_eval(S.cfg[f])); X.append(b.run(sc if el is None else sc.where(el), *per, **kw).assign(fam=f, k=kw['k']))
    return pd.concat(X).sort_values('t0').reset_index(drop=True)
def curves(t, n):
    """Per trade: first row, marks at the low and at the close, in R."""
    W = []
    for x in t.itertuples():
        a, z, j = int(x.t0), int(x.t1), int(x.j); e = O[a, j]; r = max(x.k*A[a-1, j], .005*e); c = pd.Series(C[a:z+1, j]).ffill().to_numpy(); l = np.where(np.isnan(Lw[a:z+1, j]), c, Lw[a:z+1, j]); fee = x.cost + b.night*e*(day[a:z+1] - day[a])/r; cl = (c - e)/r - fee; lo = np.maximum((l - e)/r, -1.) - fee; cl[-1] = x.R; lo[-1] = min(lo[-1], x.R) if x.R > -1 else x.R; W.append((a, z, lo, cl))
    return W
def account(W, n, risk, i, goal, stop):
    """Risk is % of the starting balance. Trades open before row i are ignored."""
    L, K = np.zeros(n + 1), np.zeros(n + 1)
    for a, z, lo, cl in W:
        if a >= i and a < stop: L[a:z+1] += lo; K[a:z+1] += cl; L[z+1:] += cl[-1]; K[z+1:] += cl[-1]
    L, K = L[:n]*risk, K[:n]*risk; prev = 0.
    for k in range(i, min(stop, n)):
        if min(L[k], K[k]) <= -.10: return 'total', k
        if min(L[k], K[k]) <= prev - .05: return 'daily', k
        if K[k] >= goal: return 'pass', k
        prev = K[k]
    return 'open', k
if __name__ == '__main__':
    n = len(day); rows = []
    for nm, per in (('2005-2015', SPAN['stock'][0]), ('2016-2026', SPAN['stock'][1])):
        t = book(per); W = curves(t, n); i0, i1 = b.span(*per); yrs = (i1 - i0)/252; o = np.zeros(n + 1)
        for a, z, *_ in W: o[a:z+1] += 1
        m = t.groupby([t.sym, t.entry_date]).size(); wk = t.groupby(t.entry_date.dt.to_period('W')).size(); print(nm, sh := f'{len(t)} trades, {len(t)/yrs/52.18:.1f} a week, {100*(t.R > 0).mean():.0f}% wins, {t.R.mean():+.3f}R, 80% range {ci(t)[0]:+.3f} to {ci(t)[1]:+.3f}', '| open at once: average', o[i0:i1].mean().round(1), 'most', int(o.max()), '| weeks without a new trade', f'{1 - len(wk)/(yrs*52.18):.0%}', '| R by year', t.groupby(t.entry_date.dt.year).R.sum().round(0).astype(int).to_dict())
        for risk in (.001, .0015, .0025, .0035, .005, .0075, .01):
            L, K = np.zeros(n + 1), np.zeros(n + 1)
            for a, z, lo, cl in W: L[a:z+1] += lo; K[a:z+1] += cl; L[z+1:] += cl[-1]; K[z+1:] += cl[-1]
            e = 1 + risk*K[i0:i1+1]; l = 1 + risk*L[i0:i1+1]; pk = np.maximum.accumulate(e); res = []
            for i in range(i0, i1 - 252, 10):
                s, k = account(W, n, risk, i, .10, i + 252)
                if s == 'pass': s, k = account(W, n, risk, k + 1, .05, i + 252) if k + 1 < i + 252 else ('open', k)
                res.append((s, k - i))
            q = [x[0] for x in res]; d = [x[1] for x in res if x[0] == 'pass']; rows.append(dict(years=nm, risk=f'{risk:.2%}', pct_a_year=round(100*(e[-1] - 1)/yrs, 1), worst_drop=round(100*(l - pk).min(), 1), worst_day=round(100*(l[1:] - e[:-1]).min(), 1), passed=round(100*np.mean([x == 'pass' for x in q])), failed=round(100*np.mean([x in ('total', 'daily') for x in q])), still_open=round(100*np.mean([x == 'open' for x in q])), median_days_to_pass=np.median(d)*7/5 if d else np.nan, starts=len(q)))
    R = pd.DataFrame(rows); R.to_csv('reports/round2_odds.csv', index=False); print(R.to_string(index=False))
