"""The strategies that reached PAPER TEST before the review, and the three left after it (`checked`), in one account: 8 places in total, first come first served, strongest first. -> reports/validation/together.csv, data/cache/val/together.pkl"""
import pickle
from judge import *
SET = dict(yours=[('AB_A1_stock',), ('AB_A2_metal',), ('AB_B1_metal',)], team=[(f'RS_T{i}',) for i in range(1, 6)]); SET['all'] = SET['yours'] + SET['team']; SET['checked'] = [('AB_A1_stock',), ('RS_T1',), ('RS_T4',)]          # checked: what the independent review left
def get(f): q = pickle.load(open(OUT/f'{f}.pkl', 'rb')); b = q['base']; return b.assign(fam=q['strategy'], rank=b.get('rank', pd.Series(0., b.index)))
def odds(r, risk, span=756, daily=.05, total=.10):
    """FTMO 2-Step from every 10th day: +10% then +5% within 3 years, on daily closes (the real rule looks inside the day, so real failures are more frequent)."""
    x = r.to_numpy()*risk/.01; res = []
    for i in range(0, len(x) - span, 10):
        st, k = 'open', i
        for goal in (.10, .05):
            e = 0.; st = 'open'
            while k < i + span:
                e += x[k]; k += 1
                if x[k-1] <= -daily or e <= -total: st = 'fail'; break
                if e >= goal: st = 'pass'; break
            if st != 'pass': break
        res.append(st)
    return tuple(round(100*np.mean([s == w for s in res])) for w in ('pass', 'fail'))
if __name__ == '__main__':
    C = pd.concat([closes('stock', get('RS_T1')), load('metal')[2]], axis=1).sort_index().ffill(); rows, keep = [], {}
    for n, L_ in SET.items():
        for cap in (4, 8, 12):
            t = pd.concat([get(f[0]) for f in L_], ignore_index=True); t = t[(t.entry_date >= '2005-02-01') & (t.entry_date <= '2026-03-11')]; a = account(t, cap); m, r = perf(a, C); r = r[:'2026-03-11']; lo, hi = S.month_ci(a); half = a.entry_date < '2016'; mc, dd = monte(r, a.R.to_numpy()); w = {f'{k:.2%}': odds(r, k) for k in (.0025, .005, .01, .015, .02)}
            keep[n, cap] = dict(t=a, r=r, dd=dd); rows.append(dict(set=n, places=cap, **m, lo90=lo, hi90=hi, R_2005_15=a.R[half].mean(), R_2016_26=a.R[~half].mean(), dd_half_risk=100*((1 + r/2).cumprod()/(1 + r/2).cumprod().cummax() - 1).min(), **mc, **{f'pass/fail {k}': f'{p}/{f}' for k, (p, f) in w.items()}))
    D = pd.DataFrame(rows); D.round(3).to_csv('reports/validation/together.csv', index=False); pickle.dump(keep, open(OUT/'together.pkl', 'wb')); pd.set_option('display.width', 300, 'display.max_columns', 60); print(D.round(2).T.to_string())
    M = pd.concat([get(f[0]).groupby(['exit_date']).R.sum().rename(get(f[0]).fam.iloc[0]) for f in SET['all']], axis=1).resample('ME').sum(); M['2005':].corr().round(2).to_csv('reports/validation/correlation.csv'); print(M['2005':].corr().round(2).to_string())
