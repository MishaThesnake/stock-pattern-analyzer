import pandas as pd
d=pd.read_parquet('data/cache/us_all.parquet'); print(d.dtypes,len(d),d.ticker.nunique(),d.date.min(),d.date.max()); print(d.head(3)); print(d.isna().sum(), (d.volume==0).sum(), d.duplicated(['ticker','date']).sum())
for s in 'XAUUSD EURUSD GBPUSD USDJPY'.split():
    x=pd.read_parquet(f'data/raw/oanda_{s}_60.parquet'); x['t']=pd.to_datetime(x.time,unit='s'); print(s,len(x),x.t.min(),x.t.max(),x.time.is_monotonic_increasing,x.time.duplicated().sum(),(x.time%3600!=0).sum(),x.isna().sum().sum(), (x.high<x[['open','close','low']].max(axis=1)).sum(), x.dtypes.to_dict())
