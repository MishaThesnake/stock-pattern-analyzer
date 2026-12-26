"""Blind rebuild of LUK BASE, long only. Readings chosen:
 - anchor = day of the highest HIGH of the 250 days ending t-1; VWAP uses (h+l+c)/3 x volume from that day to t-1
 - market on judged at close of day t (a signal may use day t)
 - stop distance 2-5% and <= ADR/2 measured from the actual entry price; ADR of t-1
 - 'top 60% of range' = (c-l)/(h-l) >= 0.4
 - touch: low<=EMA9[t-1], low>=EMA9[t-1]*(1-ADR)
 - the 3R sale and stop are live from the entry bar (next-open) or the day after (close entry)
 - 15 days = exit at the close of the 15th day held; a position open at the end of data is marked at last close
 - every ticker its own position; slot frees on the exit day, signals judged at that day's close are allowed
"""
import numpy as np, pandas as pd
d=pd.read_parquet('data/cache/us_all.parquet').sort_values(['ticker','date'],kind='stable').reset_index(drop=True)
d['dv']=d.close*d.volume
g=d.groupby('ticker',sort=False)
d['dv20']=g.dv.transform(lambda x:x.rolling(20).mean())
d['ret']=g.close.pct_change().clip(-.5,.5)
m=d[(g.dv20.shift()>=50e6)].groupby('date').ret.mean()
line=(1+m).cumprod(); mk=(line.ewm(span=9,adjust=False).mean()>line.ewm(span=21,adjust=False).mean())
d['mkt']=d.date.map(mk).fillna(False).astype(bool)
out=[]
def run(tk,x):
    n=len(x)
    if n<262: return
    o,h,l,c,v=(x[k].values.astype(float) for k in('open','high','low','close','volume')); dt=x.date.values; mkt=x.mkt.values; dv20=x.dv20.values
    C=x.close; e={s:C.ewm(span=s,adjust=False).mean().values for s in(9,21,50)}
    adr=(x.high/x.low-1).rolling(20).mean().values
    tp=(h+l+c)/3; cpv=np.concatenate([[0],np.cumsum(tp*v)]); cv=np.concatenate([[0],np.cumsum(v)])
    sigs=[]
    for t in range(260,n):
        p=t-1
        if not(mkt[t] and dv20[p]>=50e6 and adr[p]>=.05): continue
        if not(c[p]/c[p-21]-1>=.3 or c[p]/c[p-63]-1>=.3): continue
        if not(e[9][p]>e[21][p]>e[50][p]): continue
        a=p-249+int(np.argmax(h[p-249:p+1])); vw=(cpv[p+1]-cpv[a])/(cv[p+1]-cv[a]) if cv[p+1]>cv[a] else np.nan
        if not c[p]>vw: continue
        E9=e[9][p]
        if not(l[t]<=E9 and l[t]>=E9*(1-adr[p]) and c[t]>E9 and c[t]>o[t] and h[t]>l[t] and (c[t]-l[t])/(h[t]-l[t])>=.4): continue
        sigs.append(t)
    for mode in('next_open','close'):
        free=0
        for t in sigs:
            if t<free: continue
            en=t+1 if mode=='next_open' else t
            if en>=n: continue
            ep=o[en] if mode=='next_open' else c[t]; stop=l[t]; risk=ep-stop; rp=risk/ep
            if mode=='next_open' and not(.02<=(c[t]-l[t])/c[t]<=min(.05,adr[t-1]/2) and .01<=rp<=.08): continue
            if not((.02 if mode=='close' else 0)<=rp<=(min(.05,adr[t-1]/2) if mode=='close' else 9)): continue
            first=en if mode=='next_open' else t+1
            tgt=ep+3*risk; left=1.;pnl=0.;why=None;took=False
            last=first+14
            for j in range(first,n):
                if j>first and c[j-1]<e[9][j-1]: pnl+=left*(o[j]-ep);why='ema';xd=j;break
                if o[j]<=stop and (j>en): pnl+=left*(o[j]-ep);why='stop gap';xd=j;break
                if l[j]<=stop: pnl+=left*(stop-ep);why='stop';xd=j;break
                if not took and h[j]>=tgt: pnl+=.15*(max(o[j],tgt) if j>en else tgt)-.15*ep;left=.85;took=True
                if j==last: pnl+=left*(c[j]-ep);why='time';xd=j;break
            if why is None: xd=n-1; pnl+=left*(c[xd]-ep);why='open at end'
            c_rp=(c[t]-l[t])/c[t]
            out.append((tk,mode,dt[t],dt[en],dt[xd],ep,stop,pnl/risk,pnl/ep*100,why,took,c[t],c_rp,adr[t-1],a))
            free=xd
for tk,x in d.groupby('ticker',sort=False): run(tk,x)
t=pd.DataFrame(out,columns='ticker mode sig_date entry_date exit_date entry stop R pct why took3R sig_close close_riskpct adr anchor'.split())
t['year']=pd.to_datetime(t.sig_date).dt.year; t.to_csv('research/audit/luk_trades_hisreading.csv',index=False)
for m_,x in t.groupby('mode'):
    print(m_,len(x),'win',(x.R>0).mean(),'R',x.R.mean(),'se',x.R.std()/len(x)**.5,'pct',x.pct.mean()); y=x[x.year>=2011]; print(' 2011+',len(y),(y.R>0).mean(),y.R.mean(),y.pct.mean())
    print(x.groupby('year').agg(n=('R','size'),win=('R',lambda r:(r>0).mean()*100),R=('R','mean'),pct=('pct','mean')).round(3)); print(x.why.value_counts().to_dict())
