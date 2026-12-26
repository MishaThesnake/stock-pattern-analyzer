import pandas as pd, numpy as np
pd.set_option('display.width',220,'display.max_columns',30)
a=pd.read_csv('research/audit/luk_trades.csv',parse_dates=['sig_date','entry_date','exit_date'])
t=pd.read_parquet('data/cache/champ_all.parquet'); t['cfg']=t.cfg.astype(str); t['gross']=t.R+t.cost
for mode,r in(('next_open','LUK'),('close','LUK at the close')):
    x=a[a['mode']==mode]; y=t[(t.rule==r)&(t.cfg=='9|9|1')]; print('\n==',r,'mine',len(x),round(x.R.mean(),3),'his',len(y),'gross',round(y.gross.mean(),3),'net',round(y.R.mean(),3),'win',(y.R>0).mean(),'pct',y.pct.mean())
    m=x.merge(y,left_on=['ticker','sig_date'],right_on=['sym','sig_date'],how='outer',suffixes=('','_h')); b=m[m.R.notna()&m.R_h.notna()]; print('shared',len(b),'same exit date',(b.exit_date==b.exit_date_h).sum(),'same R',(abs(b.R-b.gross)<.01).sum(),'mean diff',(b.R-b.gross).mean(),'entry diff max',abs(b.entry/b.entry_h-1).max())
    d=b[abs(b.R-b.gross)>=.01]; print(d[['ticker','sig_date','entry_date','exit_date','exit_date_h','why','took3R','R','gross']].head(25).to_string())
    print('diff by my exit reason',d.groupby('why').size().to_dict())
    o=m[m.R_h.isna()]; h=m[m.R.isna()]; print('only mine',len(o),'avg',o.R.mean()); print(o[['ticker','sig_date','entry','stop','sig_close','close_riskpct','adr','why','R']].head(60).to_string()); print('only his',len(h),'avg gross',h.gross.mean(),'width',h.width.describe().round(4).to_dict()); w=h.width; print('his width at entry <2%:',(w<.02).sum(),' >5%:',(w>.05).sum(),' within:',w.between(.02,.05).sum()); print(h[h.width.between(.02,.05)][['sym','sig_date','entry_date_h','entry_h','stop_h','width','gross']].to_string())
