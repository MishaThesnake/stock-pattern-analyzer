import pandas as pd
a=pd.read_csv('research/audit/luk_trades.csv')
for m,x in a.groupby('mode'):
    x=x.sort_values('R',ascending=False); net=x.R-.14/((x.entry-x.stop)/x.entry*100)-.0; print(m,len(x),'gross',x.R.mean(),'after 0.07%/side only',net.mean(),{k:round(x.R.iloc[k:].mean(),3) for k in(1,3,5,10)}); print(x.head(6)[['ticker','sig_date','R','pct']].to_string())
