"""The biggest LUK winners in a second price file already on disk (data/raw/long_us.parquet)."""
import pandas as pd
x=pd.read_parquet('data/raw/long_us.parquet'); x['date']=pd.to_datetime(x.timestamp,unit='s',utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize(); print('tickers',x.ticker.nunique(),x.date.min(),x.date.max())
d=pd.read_parquet('data/cache/us_all.parquet')
for s,a,b in(('MARA','2023-12-12','2024-01-02'),('PLUG','2014-02-24','2014-03-12'),('LXRX','2020-12-31','2021-01-26'),('TMDX','2025-05-05','2025-05-28'),('CRDO','2025-08-25','2025-09-17'),('PENN','2020-12-07','2020-12-29'),('SYM','2025-09-30','2025-10-20'),('TGTX','2023-01-20','2023-02-13'),('VKTX','2024-02-05','2024-02-29')):
    g=d[(d.ticker==s)&d.date.between(a,b)]; m=g.merge(x[x.ticker==s],on='date',suffixes=('','_2')); print(s,'days',len(g),'shared',len(m),*(f'max {k} gap {100*(m[k]/m[k+"_2"]-1).abs().max():.3f}%' for k in('open','high','low','close')) if len(m) else ('not in the second file',))
