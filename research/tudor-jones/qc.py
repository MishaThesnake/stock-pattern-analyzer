"""Data check of every series: span, missing days, odd bars, agreement of the price unit with FTMO's. Reads no results."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib import *
C = costs(); R = []
for s, (o, g, m) in M.items():
    if s not in C: print('MISSING FILE', s, o); continue
    d = raw(o); c = d.close; q = np.log(c).diff(); sd = q.rolling(100).std().shift(); gap = d.index.to_series().diff().dt.days; y = d.groupby(d.index.year).size()
    bad = ((d.high < d[['open', 'close']].max(axis=1)) | (d.low > d[['open', 'close']].min(axis=1))).sum(); flat = (d.high == d.low).sum(); spike = ((q.abs() > 8*sd) & (q.shift(-1)*q < 0) & (q.shift(-1).abs() > 6*sd)).sum()
    tr = (d.high - d.low)/c; wick = ((tr > 10*tr.rolling(50).median().shift()) & (d.index.year >= 2005)).sum()
    R.append(dict(sym=s, grp=g, first=d.index[0].date(), last=d.index[-1].date(), n=len(d), price=c.iloc[-1]*m, maxgap=int(gap.max()), gaps7=int((gap['2006':] > 7).sum()), yrs_lt240=','.join(str(k)[2:] for k, v in y.items() if v < 240 and k not in (d.index[0].year, 2026)), bad=bad, flat=flat, spike=spike, wick=wick, opgap=((d.open/c.shift() - 1).abs() > .03).sum(),
        side=C[s]['side'], sw_long=C[s]['raw'][0], sw_short=C[s]['raw'][1], maxmove=q.abs().max()*100))
pd.set_option('display.width', 300); print(pd.DataFrame(R).round(3).to_string(index=False))
