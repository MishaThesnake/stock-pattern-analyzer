"""Universe checks: rebuild the top-50 list from the raw file, survivors, and the $5 filter on adjusted prices."""
import sys; sys.path.insert(0, 'research/stress')
from team_simons import *
import lib, paper_r2
d = pd.read_parquet('data/cache/us_all.parquet'); last = d.groupby('ticker').date.max(); print('raw file tickers', len(last), 'ending before 2026-01-01:', int((last < '2026-01-01').sum()), [t for t in ('LEH', 'BSC', 'WB', 'YHOO', 'TWTR', 'ATVI', 'SIVB', 'FRC') if t in last.index])
d = lib.fill(d); d = d[~d.ticker.isin(lib.ETF)]; X = {k: d.pivot(index='date', columns='ticker', values=k) for k in ('open', 'high', 'low', 'close', 'volume')}; del d
X = {k: v[X['close'].notna().sum(axis=1) > 500] for k, v in X.items()}; c = X['close']; a = (c*X['volume']).rolling(250, min_periods=200).mean(); ym = a.index.strftime('%Y%m'); first = np.r_[True, ym[1:] != ym[:-1]]
W = pd.read_pickle('data/cache/r2/stock.pkl'); ftn = list(paper_r2.listed())
top = (a[first].rank(axis=1, ascending=False) <= 50).reindex(a.index).ffill().fillna(False).astype(bool) & c.notna()
mk = c.pct_change(fill_method=None).clip(-.5, .5).where(a.shift() > 5e6).mean(axis=1).fillna(0).add(1).cumprod()
lagged = (a.shift()[first].rank(axis=1, ascending=False) <= 50).reindex(a.index).ffill().fillna(False).astype(bool) & c.notna()
print('market line same as cached:', float((mk/W['mkt'] - 1).abs().max()))
for lab, el in (('as tested (> $5)', top & (c > 5)), ('no $5 filter', top), ('ranking one day later', lagged & (c > 5))):
    k = el.columns[el.any()]; D = Data({q: X[q][k] for q in ('open', 'high', 'low', 'close')} | dict(elig=el[k], mkt=mk)); ft = np.isin(D.names, ftn)
    if lab.startswith('as'): e0 = W['elig'].reindex(index=el.index, columns=k, fill_value=False); print('list cells that differ from cached:', int((e0 != el[k]).sum().sum()))
    print(lab, 'FTMO names', ft.sum()); [print(f'  {n:11s}{s[:4]}', line(account(D, u, s, z, ft), s, z)) for n, u in SETS for s, z in SPANS]
