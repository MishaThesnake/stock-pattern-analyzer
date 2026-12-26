import sys; sys.path[:0]=['.','research/lab','research/audit']
import numpy as np, pandas as pd, s0, s0_blind as B
from falcon import fx
pd.set_option('display.width',220,'display.max_columns',30)
src=sys.argv[1]
mine=pd.concat([pd.read_csv('research/audit/s0_trades.csv')]); 
if src=='import':
    L=[]
    for s in s0.SYMS:
        d=s0.one_hour(fx.hourly(s))
        for sh in(False,True): L.append(s0.run(d,dict(side=0,swap=0),sh,only={s0.BASE}).assign(sym=s))
    h=pd.concat(L)
else: h=pd.read_parquet('data/cache/lab_s0.parquet'); h=h[h.cfg==s0.BASE].copy()
h['gross']=h.R+h.cost; h['side']=np.where(h.short,-1,1)
ny=lambda t:pd.to_datetime(t,unit='s',utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)+pd.Timedelta(hours=8)
mine['entry_date']=ny(mine.entry_time); mine['exit_date']=ny(mine.exit_time); h['entry_date']=h.entry_date.astype('datetime64[us]'); h['exit_date']=h.exit_date.astype('datetime64[us]'); mine['entry_date']=mine.entry_date.astype('datetime64[us]'); mine['exit_date']=mine.exit_date.astype('datetime64[us]')
m=mine.merge(h,on=['sym','side','entry_date'],how='outer',suffixes=('','_h')); j=m[m.R.notna()&m.R_h.notna()]
print(src,'mine',len(mine),mine.R.mean(),'his',len(h),'gross',h.gross.mean(),'net',h.R.mean(),'shared',len(j),'same R',(abs(j.R-j.gross)<.005).sum(),'same exit bar',(j.exit_date==j.exit_date_h).sum(),'only mine',m.R_h.isna().sum(),'only his',m.R.isna().sum())
q=j[abs(j.R-j.gross)>=.005]; print('differences by my exit reason',q.why.value_counts().to_dict(),'mean gap',(q.R-q.gross).mean(),'max',abs(q.R-q.gross).max()); print(q[q.why!='time'].head(10)[['sym','side','entry_date','exit_date','exit_date_h','why','R','gross']])
print(m[m.R.isna()|m.R_h.isna()][['sym','side','entry_date','why','R','gross']].head(20))
