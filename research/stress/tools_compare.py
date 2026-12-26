"""Which outside checker is better than check_trades.py? Written before any result.
Truth is known: strategies WITHOUT an edge, so a 5% test should wrongly pass about 5%. A: our market-dip trades, average removed, each month's results flipped by a coin
(keeps trades of one month moving together). B: independent coin flips. C: best of 40 no-edge strategies, 60 trades each, every tool told that 40 were tried.
D: power, 0.10R of true edge added to A. Better = false passes nearest 5% in A, B and C, then higher D. python research/stress/tools_compare.py <tools folder> [seed]
First run (seed 7): the old month-only check_trades.py wrongly passed 32.5% in C. It now also tests trades one by one and keeps the worse answer; seeds 11 to 13 are the fresh check."""
import contextlib, importlib.util, io, sys
import numpy as np, pandas as pd
sys.path[:0] = ['.', sys.argv[1] + '/skill-backtest-overfit/scripts']
import check_trades as c, deflated_sharpe as ds
sp = importlib.util.spec_from_file_location('suite', sys.argv[1] + '/Trading-Model-Analysis-Suite/alpha_stat_significance.py'); st = importlib.util.module_from_spec(sp); sp.loader.exec_module(st)
def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()): return f(*a)
def daily(t): return t.groupby('date').R.sum().reindex(pd.bdate_range(t.date.min(), t.date.max()), fill_value=0).to_numpy()
def ps(t):
    r = t.R.to_numpy(); n = len(r); from scipy import stats
    return dict(ours=c.luck(t)['noedge'], suite_t=stats.ttest_1samp(r, 0, alternative='greater').pvalue, suite_flip=quiet(st.monte_carlo_sign_flip, r, 1000), suite_boot=quiet(st.block_bootstrap, r, 200, 400)[2],
                overfit=1 - ds.probabilistic_sharpe_ratio(ds.sharpe_ratio(daily(t)), 0., len(daily(t)), *ds._skew_kurt(daily(t))))
rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 7); base = c.load('examples/market_dip_trades.csv'); base['R'] -= base.R.mean(); m = c.months(base)[0]
def null(add=0): return base.assign(R=base.R*rng.choice([-1., 1.], m.max() + 1)[m] + add)
def coin(): return base.assign(R=rng.choice([-1., 1.], len(base)))
out = {}
for k, f, n in (('A clustered, no edge', null, 200), ('B independent, no edge', coin, 200), ('D true edge 0.10R', lambda: null(.10), 100)): out[k] = (pd.DataFrame([ps(f()) for _ in range(n)]) < .05).mean()*100
d = pd.bdate_range('2025-01-06', periods=240)[::4]; rows = []
for _ in range(200):
    X = rng.choice([-1., 1.], (40, 60)); b = X[X.sum(1).argmax()]; t = pd.DataFrame(dict(date=d, R=b)); p = c.luck(t)['noedge']; from scipy import stats; q = stats.ttest_1samp(b, 0, alternative='greater').pvalue
    sr = np.array([ds.sharpe_ratio(x) for x in X]); s0 = ds.expected_max_sharpe(sr.var(ddof=1), 40)
    rows.append(dict(ours=c.best_of(p, 40), suite_t=min(1, 40*q), overfit=1 - ds.probabilistic_sharpe_ratio(ds.sharpe_ratio(b), s0, 60, *ds._skew_kurt(b))))
out['C best of 40, no edge'] = (pd.DataFrame(rows) < .05).mean()*100
r = pd.DataFrame(out).T.round(1); r.to_csv(f'research/stress/tools_compare{sys.argv[2] if len(sys.argv) > 2 else 7}.csv'); print('wrongly (A, B, C) or rightly (D) passed, %'); print(r.to_string())
