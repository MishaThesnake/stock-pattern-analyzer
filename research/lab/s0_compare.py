"""Trade-by-trade comparison of the five engines -> reports/lab_engines.csv"""
import numpy as np, pandas as pd
D = 'data/cache/eng_'; SY = ['XAUUSD', 'EURUSD', 'GBPUSD', 'USDJPY']; START = '2016-01-01'
def load(e):
    T = []
    for s in SY:
        t = pd.read_parquet(f'{D}{s}_{e}.parquet'); t = t.assign(side=np.where(t.short, 's', 'l')) if e == 'numba' else t
        for c in ('entry_date', 'exit_date'): t[c] = pd.to_datetime(t[c]).astype('datetime64[us]').dt.round('min')
        t = t[t.entry_date > START]; g = np.where(t.side == 'l', 1, -1); t['R'] = (t.exit - t.entry)*g/((t.entry - t.stop)*g); T.append(t.assign(sym=s)[['sym', 'side', 'entry_date', 'exit_date', 'entry', 'stop', 'exit', 'R']])
    return pd.concat(T)
if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_columns', 30)
    A = load('numba'); K = ['sym', 'side', 'entry_date']; rows = [dict(engine='1 own loop (numba)', trades=len(A), avgR_no_costs=A.R.mean())]
    for n, e in (('2 own arrays (rebuilt from text)', 'vector'), ('3 Backtrader', 'backtrader'), ('4 backtesting.py', 'backtesting'), ('5 VectorBT', 'vectorbt')):
        B = load(e); m = A.merge(B, on=K, how='outer', suffixes=('', '_b')); j = m[m.R.notna() & m.R_b.notna()]; d = (j.R - j.R_b).abs(); same_exit = j.exit_date == j.exit_date_b; bad = j[d >= .005]
        rows.append(dict(engine=n, trades=len(B), avgR_no_costs=B.R.mean(), same_entry=len(j), only_engine1=int(m.R_b.isna().sum()), only_this=int(m.R.isna().sum()), same_exit_bar=int(same_exit.sum()), same_R=int((d < .005).sum()), avgR_gap_on_shared=(j.R_b - j.R).mean(), entry_gap_max=((j.entry - j.entry_b).abs()/j.entry).max()))
        print('\n', n, 'largest differences'); print(bad.assign(d=d).sort_values('d', ascending=False).head(4)[[*K, 'exit_date', 'exit_date_b', 'entry', 'stop', 'exit', 'exit_b', 'R', 'R_b']].to_string(index=False)); print('  of', len(bad), 'different: closed on the entry bar in engine 1:', int((bad.exit_date == bad.entry_date).sum()))
    r = pd.DataFrame(rows).round(4); r.to_csv('reports/lab_engines.csv', index=False); print(r.to_string(index=False))
