"""What G2 adds to F1+F3+F4+F8 in one account: FTMO shares, 2016-Mar 2026 (seen years), 1% risk, 4 or 8 open, 2-Step within 3 years. Comparison only. -> reports/round3_account.csv"""
import sys; sys.path[:0] = ['.', 'research/round2', 'research/round3']
from risky import *
import run3
from attack3 import CFG
g = run3.bench('G2'); assert (g.days == b.days).all() and (g.names == b.names).all(); el = F['elig'] & np.isin(F['elig'].columns, list(FT)); per = ('2016-01-01', '2026-03-11'); rows = []; i0, i1 = b.span(*per); y = (i1 - i0)/252; base = book(per, el=el).assign(set='')
def extra(ctl): sc, kw = run3.rule(g.F, 'G2', CFG, ctl); return g.run(sc.where(el), *per, **kw).assign(fam='G2', k=3.)
for nm, t in (('four', base), ('four + G2', pd.concat([base, extra(False)])), ('four + any growth (hindsight)', pd.concat([base, extra(True)]))):
    t = t.sort_values('t0', kind='stable').reset_index(drop=True); W = sorted(curves(t, len(day)), key=lambda x: x[0])
    for cap in (4, 8):
        _, K, taken = path(W, i0, i1 + 1, cap); starts = range(i0, i1 - 756, 10)
        for daily, goal2 in ((.05, .05), (.03, .06)):
            r = []
            for i in starts:
                s, k = phase(*(x*.01 for x in path(W, i, i + 756, cap)[:2]), .10, daily)
                if s == 'pass': s = phase(*(x*.01 for x in path(W, i + k + 1, i + 756, cap)[:2]), goal2, daily)[0] if i + k + 1 < i + 756 else 'open'
                r.append(s)
            rows.append(dict(set=nm, cap=cap, daily=f'{daily:.0%}', signals_a_month=round(len(t)/y/12, 1), taken_a_month=round(taken/y/12, 1), avg_R=round(t.R.mean(), 3), passed=round(100*np.mean([s == 'pass' for s in r])), failed=round(100*np.mean([s == 'fail' for s in r])), pct_a_year=round(K[-1]/y, 1)))
R = pd.DataFrame(rows); R.to_csv('reports/round3_account.csv', index=False); print(R.to_string(index=False))
