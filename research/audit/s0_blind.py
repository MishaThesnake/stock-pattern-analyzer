"""Blind rebuild of S0 BASE. Readings chosen where the protocol is open:
 - 'last 8 bars' and '8-bar low' include the signal bar; touch = low <= that bar's own EMA20
 - risk (0.5-6 ATR) measured from the actual entry open, ATR of the signal bar
 - 120 hours = 120 one-hour BARS held, exit at close of the 120th (variant: clock hours)
 - sells: prices negated, same code; buys and sells independent
 - a position that closes inside bar j frees the slot for the signal at j's close
"""
import sys, numpy as np, pandas as pd
def load(sym):
    d=pd.read_parquet(f'data/raw/oanda_{sym}_60.parquet')[['time','open','high','low','close']]
    s='2006-04-01' if sym=='XAUUSD' else '2005-01-03'
    d=d[d.time>=pd.Timestamp(s,tz='UTC').timestamp()].reset_index(drop=True)
    return d
def features(d,side):
    d=d.copy()
    if side<0:
        o,h,l,c=-d.open,-d.low,-d.high,-d.close
        d['open'],d['high'],d['low'],d['close']=o,h,l,c
    ny=pd.to_datetime(d.time,unit='s',utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)+pd.Timedelta(hours=7)
    d['clock']=ny
    d['b4']=ny.dt.normalize()+pd.to_timedelta(ny.dt.hour//4*4,unit='h')
    b=d.groupby('b4').agg(close=('close','last'))
    b['e50']=b.close.ewm(span=50,adjust=False).mean(); b['e200']=b.close.ewm(span=200,adjust=False).mean()
    b['up']=(b.e50>b.e200)&(b.close>b.e50)
    # at the close of a 1H bar, last 4H bar whose END is <= that moment
    ends=(b.index+pd.Timedelta(hours=4)).values; nowv=(ny+pd.Timedelta(hours=1)).values
    k=np.searchsorted(ends,nowv,side='right')-1
    up=b.up.values; d['trend']=np.where(k>=0,up[np.maximum(k,0)],False)
    pc=d.close.shift(); tr=pd.concat([d.high-d.low,(d.high-pc).abs(),(d.low-pc).abs()],axis=1).max(axis=1)
    d['atr']=tr.rolling(14).mean()
    d['e20']=d.close.ewm(span=20,adjust=False).mean()
    ch=d.close.diff(); up_=ch.clip(lower=0).ewm(alpha=1/14,adjust=False).mean(); dn=(-ch).clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
    d['rsi']=100-100/(1+up_/dn)
    touch=(d.low<=d.e20).rolling(8).max()==1
    d['low8']=d.low.rolling(8).min()
    d['sig']=d.trend.astype(bool)&touch&(d.close>d.e20)&(d.close>d.high.shift().rolling(3).max())&(d.rsi>50)&(d.rsi>d.rsi.shift())
    return d
def trades(d,sym,side,clock120=False):
    o,h,l,c,t=(d[x].values for x in ('open','high','low','close','time')); sig=d.sig.values; atr=d.atr.values; low8=d.low8.values
    out=[]; i=1000; n=len(d)
    while i<n-1:
        if not sig[i]: i+=1; continue
        e=i+1; ep=o[e]; stop=low8[i]-.25*atr[i]; risk=ep-stop
        if not(.5*atr[i]<=risk<=6*atr[i]): i+=1; continue
        tgt=ep+2*risk; j=e; why=None
        while j<n:
            if clock120 and t[j]>=t[e]+120*3600: xp,why=o[j],'time';break
            if j>e and o[j]<=stop: xp,why=o[j],'stop gap';break
            if l[j]<=stop: xp,why=stop,'stop';break
            if j>e and o[j]>=tgt: xp,why=o[j],'target gap';break
            if h[j]>=tgt: xp,why=tgt,'target';break
            if not clock120 and j==e+119: xp,why=c[j],'time';break
            j+=1
        if why is None: break   # still open at end of data
        out.append((sym,side,t[i],t[e],t[j],ep*side,stop*side,xp*side,risk,(xp-ep)/risk,(xp-ep)/(ep*side)*100,why))
        i=j
    return pd.DataFrame(out,columns='sym side sig_time entry_time exit_time entry stop exit risk R pct why'.split())
if __name__=='__main__':
    allr=[];v=[]
    for s in 'XAUUSD EURUSD GBPUSD USDJPY'.split():
        d=load(s)
        for side in (1,-1):
            f=features(d,side); allr.append(trades(f,s,side)); v.append(trades(f,s,side,True))
    a=pd.concat(allr); a['year']=pd.to_datetime(a.entry_time,unit='s').dt.year; a.to_csv('research/audit/s0_trades.csv',index=False)
    b=pd.concat(v); b.to_csv('research/audit/s0_trades_clock120.csv',index=False)
    g=lambda x:x.agg(n=('R','size'),win=('R',lambda r:(r>0).mean()*100),R=('R','mean'),pct=('pct','mean')).round(4)
    print(g(a.groupby(['sym','side'])));print(g(a.groupby('year')))
    for n,x in(('bars120',a),('clock120',b)): print(n,len(x),'win',(x.R>0).mean(),'R',x.R.mean(),'se',x.R.std()/len(x)**.5,'pct',x.pct.mean())
    print(a.why.value_counts())
