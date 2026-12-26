"""One set of checks for every rule, so nothing gets special treatment."""
import numpy as np, pandas as pd
import stats as S
TRIALS = 160
T = pd.Timestamp
CRISES = {'2008 crash': ('2008-09-01', '2009-03-31'), 'Aug 2011': ('2011-07-20', '2011-10-10'), 'Swiss franc shock': ('2015-01-05', '2015-02-15'), 'China scare': ('2015-08-10', '2016-02-20'), 'Brexit': ('2016-06-15', '2016-07-31'), 'Covid': ('2020-02-15', '2020-04-30'), '2022 bear': ('2022-01-01', '2022-10-31'), 'Yen unwind': ('2024-07-25', '2024-08-31'), 'Tariff shock': ('2025-03-25', '2025-05-10')}

def line(t): lo, hi = S.month_ci(t) if len(t) >= 30 else (np.nan, np.nan); return dict(trades=len(t), win=100*(t.R > 0).mean(), avgR=t.R.mean(), lo90=lo, hi90=hi, avgR_2x=(t.R - t.cost).mean(), before_costs=(t.R + t.cost).mean())

def judge(t, names, start, end, first=5, seed=0):
    """t: trades of every configuration (cfg, entry_date, exit_date, R, cost). names[0] = BASE. Returns the numbers for the master report."""
    b = t[t.cfg == names[0]]; M = S.weekly(t, names, start, end); g = t.groupby('cfg', observed=True).R.mean().reindex(names); x = M[names[0]]; sr = S.sharpe(M.to_numpy()); best = names[int(np.argmax(sr))]; wk = len(M); ra, _ = S.walk(M, t, 5, False, first); an, pk = S.walk(M, t, 5, True, first); p = S.pbo(M); cp = S.cpcv(M); w, h = S.spa(M, seed=seed); dd, lose = S.drawdowns(b.R, seed=seed); mw = S.min_weeks(x); d0, _ = S.dsr(x, sr, TRIALS); d1, _ = S.dsr(M[best], sr, TRIALS)
    return line(b) | dict(per_week=len(b)/wk, years_up=f'{int((b.groupby(b.entry_date.dt.year).R.sum() > 0).sum())}/{b.entry_date.dt.year.nunique()}', grid_up=100*(g > 0).mean(), grid_median=g.median(), best_cfg=best, best_avgR=g[best], wf_rolling=ra.R.mean(), wf_anchored=an.R.mean(), wf_anch_lo=S.month_ci(an)[0], wf_trades=len(an), pbo=100*p['pbo'], cpcv_up=100*(cp > 0).mean(), white_p=w, spa_p=h, psr_base=100*S.psr(x), dsr_base=100*d0, dsr_best=100*d1, min_years=mw/52 if np.isfinite(mw) else np.inf, have_years=wk/52, mc_dd_med=dd[0], mc_dd_bad=dd[1], mc_lose=100*lose)

def marks(r, null_p, extra=None):
    m = {'1 avg above 0 with range': r['lo90'] > 0, '2 double costs': r['avgR_2x'] > 0, '3 walk-forward both': r['wf_rolling'] > 0 and r['wf_anchored'] > 0, '4 beats null': null_p < .05, '5 PBO<20%': r['pbo'] < 20, '6 deflated Sharpe>95%': r['dsr_base'] >= 95, '7 SPA p<5%': r['spa_p'] < .05, '8 75% of grid up': r['grid_up'] >= 75}; return m | (extra or {})

def crises(b): return pd.DataFrame([dict(period=k) | (lambda q: dict(trades=len(q), win=100*(q.R > 0).mean() if len(q) else np.nan, avgR=q.R.mean(), totalR=q.R.sum()))(b[(b.entry_date >= T(a)) & (b.entry_date <= T(z))]) for k, (a, z) in CRISES.items()])
