"""T5 growth numbers known in time? Price sources mixed? How long would a paper test need? FTMO swap per cent."""
from common import *
import os; os.chdir(ROOT)
import run3, lib; from falcon import data
b = run3.bench('G2'); A, Z = '2010-07-01', '2026-03-11'; sc, kw = run3.rule(b.F, 'G2', (.1, -99, 20, 1)); kw.pop('d', None); t = b.run(sc, A, Z, **kw)
d = pd.read_parquet(run3.EARN); d['f'] = pd.to_datetime(d.first_tradeable_session).dt.tz_localize(None).dt.normalize(); d['acc'] = pd.to_datetime(d.statement_accepted_at).dt.tz_convert('America/New_York').dt.tz_localize(None); ix = b.days; pos = {}
for x in d[d.ticker.isin(b.names)].sort_values('announced_at').itertuples(): pos.setdefault((x.ticker, ix.searchsorted(x.f)), x.acc)
t['acc'] = [pos.get((s, int(k) - 1)) for s, k in zip(t.sym, t.t0)]; t['acc'] = pd.to_datetime(t.acc); known = (t.acc < t.entry_date + pd.Timedelta(hours=9.5)); rows = []
for nm, x in (('all T5 trades', t), ('growth numbers filed before the entry', t[known]), ('filed AFTER the entry (the test already used them)', t[~known])): lo, hi, p = mci(x) if len(x) > 9 else (np.nan,)*3; rows.append(dict(test=nm, n=len(x), R=x.R.mean(), lo90=lo, hi90=hi, p0=p))
fk = np.full(sc.shape, False); 
for (s, k), a in pos.items():
    if k < len(ix) and s in b.names and a == a and a < ix[min(k + 1, len(ix) - 1)] + pd.Timedelta(hours=9.5): fk[k, b.names.get_loc(s)] = True
x = b.run(sc.where(fk), A, Z, **kw); lo, hi, p = mci(x); rows.append(dict(test='rule run again with only the signals whose numbers were filed in time', n=len(x), R=x.R.mean(), lo90=lo, hi90=hi, p0=p))
show(pd.DataFrame(rows)); pd.DataFrame(rows).round(4).to_csv(pathlib.Path(__file__).parent/'out_t5.csv', index=False)
print('\nTwo price sources in one panel: close in us_all / close in the second source'); L = data.stocks_long(); C = b.F['close']
for s in ('KO', 'XOM', 'MSFT', 'JNJ', 'T'): print('  ', s, [(y, round(float(C[s].loc[y].iloc[0]/L[s].close.reindex(C.index).loc[y].iloc[0]), 3)) for y in ('2010-06', '2015-06', '2020-06', '2026-03')])
E_ = lib.panel('stock')['elig']; print('   members from the second source (price without dividends), share of member days:', round(float(E_[[c for c in E_ if c in ('AAPL', 'ABBV', 'ABT', 'ACN', 'ADBE', 'AIG', 'BRK-B', 'ABNB', 'ADM', 'AFL', 'A')]].to_numpy().sum()/E_.to_numpy().sum()), 3))
print('\nTrades a paper test needs (80% chance to see an average above zero at 95%), if the tested average is the true one'); rows = []
for i, c in CAND: q = trades(i, c); yrs = (q.entry_date.max() - q.entry_date.min()).days/365.25; se = (mci(q, q=(16, 84))[1] - mci(q, q=(16, 84))[0])/2; n = (2.486*se/q.R.mean())**2*len(q); rows.append(dict(id=i, cls=c, R=q.R.mean(), sd=q.R.std(), trades_a_year=len(q)/yrs, trades_needed=n, years_needed=n/(len(q)/yrs), trades_in_12_weeks=len(q)/yrs*12/52.18))
show(pd.DataFrame(rows), 2); pd.DataFrame(rows).round(3).to_csv(pathlib.Path(__file__).parent/'out_power.csv', index=False)
w = data.stooq(); print('\nFTMO long swap, % a night (point = 0.01; silver 0.001):', {s: round(100*p*k/w[s].close.iloc[-1], 4) for s, p, k in (('XAUUSD', 85, .01), ('XAGUSD', 12.05, .001), ('XPTUSD', 43.21, .01))})
