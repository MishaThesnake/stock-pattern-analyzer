"""Palladium with a wider spread (0.10% a side) and FTMO's own swap (42.34 points of 0.01 on the last price). Same for platinum at its real swap."""
from common import *
import os; os.chdir(ROOT)
import signals as X, world; from engine import run, account; rows = []
def oanda(s): d = pd.read_parquet(f'data/raw/oanda_{s}_D.parquet').sort_values('time'); d.index = (pd.to_datetime(d.time, unit='s') + pd.Timedelta(hours=12)).dt.normalize(); d = d[~d.index.duplicated()]; return d[d.index.dayofweek < 5]
for s, side, night in (('XPDUSD', .001, .4234/oanda('XPDUSD').close.iloc[-1]), ('XPTUSD', .000164, .4321/oanda('XPTUSD').close.iloc[-1])):
    d = oanda(s)[['open', 'high', 'low', 'close', 'volume']].copy(); d['atr'] = X.atr(d)
    for n in (50, 150, 200): d[f'm{n}'] = d.close.rolling(n).mean()
    b = world.bars(d)
    for st, g in (('A2', (20, 2., 50)), ('B1', (20, 1., 1.))): sig, p = X.orders(st, d, 'metal', np.nan, g); z = run(b, sig & (d.index >= T('2005-01-03')), **p); R = (z[:, 5] - z[:, 3])/z[:, 4] - side*(z[:, 3] + z[:, 5])/z[:, 4] - night*z[:, 7]/z[:, 4]; t = pd.DataFrame(dict(entry_date=d.index[z[:, 1].astype(int)], R=R)); lo, hi, pp = mci(t); rows.append(dict(market=s, id=st, side_pct=100*side, night_pct=100*night, n=len(t), R=t.R.mean(), lo90=lo, hi90=hi, p0=pp, R_to_2015=t.R[t.entry_date < '2016'].mean(), R_2016_on=t.R[t.entry_date >= '2016'].mean(), less5=t.R.sort_values().iloc[:-5].mean()))
show(pd.DataFrame(rows)); pd.DataFrame(rows).round(4).to_csv(pathlib.Path(__file__).parent/'out_palladium.csv', index=False)
