"""The owner's idea (2026-12-20): buy before the report when the company is expected to do well. Expected = analysts' forecast EPS against the EPS of the same quarter a year before (Nasdaq calendar). Descriptive, seen years, forecasts as shown today. -> reports/expected_good.csv"""
import sys; sys.path.insert(0, '.')
import numpy as np, pandas as pd
import earnings_history as h
M = pd.read_csv('reports/earnings_moves.csv', parse_dates=['listed', 'session']).sort_values(['sym', 'session']); P = h.prices(); rows = []
for t, x in M.groupby('sym'):
    c = P[t].close; x = x.reset_index(drop=True)
    for q in x.itertuples():
        old = x[(x.session < q.session) & ((q.session - x.session).dt.days.between(330, 400))]
        if old.empty or q.forecast != q.forecast or not old.eps.iloc[-1] > 0: continue
        i = c.index.get_loc(q.session)
        if i < 6: continue
        past = x[(x.session < q.session) & (x.surprise != '')]; f = lambda a, b: c.iloc[b]/c.iloc[a] - 1 if b < len(c) else np.nan; night = .0022
        rows.append(dict(sym=t, session=q.session, growth=q.forecast/old.eps.iloc[-1] - 1, beats=(past.surprise == 'beat').mean(), surprise=q.surprise, through=f(i-1, i) - .0016, week=f(i-6, i) - .0030, after20=f(i-1, i+20) - .0075, before=f(i-6, i-1)))
D = pd.DataFrame(rows); rng = np.random.default_rng(0)
def ci(x):
    g = x.groupby(x.session.dt.to_period('Q'))[k].agg(['sum', 'count']).to_numpy(); m = g[rng.integers(0, len(g), (2000, len(g)))].sum(1); return np.quantile(m[:, 0]/m[:, 1], [.1, .9])
out = []
for nm, x in (('all', D), ('expected to fall', D[D.growth < 0]), ('expected 0 to 10% up', D[D.growth.between(0, .1)]), ('expected 10%+ up', D[D.growth >= .1]), ('expected 25%+ up', D[D.growth >= .25]), ('25%+ up and beat 80%+ of past reports', D[(D.growth >= .25) & (D.beats >= .8)])):
    r = dict(group=nm, n=len(x), beat=round(100*(x.surprise == 'beat').mean()))
    for k in ('through', 'week', 'after20'): v = x.dropna(subset=[k]); lo, hi = ci(v); r |= {k: round(100*v[k].mean(), 2), k + '_range': f'{100*lo:+.1f} to {100*hi:+.1f}', k + '_up': round(100*(v[k] > 0).mean())}
    r['worst'] = round(100*x.through.min()); out.append(r)
R = pd.DataFrame(out); R.to_csv('reports/expected_good.csv', index=False); pd.set_option('display.width', 260, 'display.max_columns', 30); print(D.session.min().date(), D.session.max().date()); print(R.to_string(index=False))
c = {t: x.close for t, x in P.items()}; b20 = np.mean([100*(x.loc['2023-11':].pct_change(21).mean() - .0075) for t, x in c.items() if t in set(D.sym)]); print('any 21 sessions, same shares and costs', round(b20, 2), '| any 1 session', round(np.mean([100*(x.loc['2023-11':].pct_change().mean() - .0016) for t, x in c.items() if t in set(D.sym)]), 2))
N = pd.read_parquet('data/raw/nasdaq_earnings.parquet'); N = N[(N.date > '2026-12-20') & (N.last_eps > 0)].copy(); N['growth'] = N.forecast/N.last_eps - 1; print(N[N.growth >= .25].sort_values('date')[['sym', 'date', 'forecast', 'last_eps', 'growth']].round(2).to_string(index=False))
