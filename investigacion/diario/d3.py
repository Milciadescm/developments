import sys; sys.path.insert(0,'/tmp/claude-0/s/006726243663/scratchpad')
from d1 import *
s=load_long('XAGUSD'); g=load_long('XAUUSD')
for z in(s,g): z.index=z.index.tz_localize(None)
g=g.reindex(s.index).ffill(); gc=g.Close
def don(d,sig,p,ex,k):
    O,H,L,C=(d[q].values for q in('Open','High','Low','Close')); c=d.Close; tr=pd.concat([d.High-d.Low,(d.High-c.shift()).abs(),(d.Low-c.shift()).abs()],axis=1).max(axis=1); A=tr.ewm(alpha=1/20,adjust=False).mean().values
    ll=d.Low.rolling(ex).min().shift().values; T=d.index; out=[]; i=252; n=len(C)
    while i<n-1:
        if not sig[i]: i+=1; continue
        e=O[i+1]; st_=e-k*A[i]; x=None
        for j in range(i+1,n):
            if L[j]<=st_: x=min(O[j],st_) if j>i+1 else st_; break
            if C[j]<ll[j] and j<n-1: x=O[j+1]; j+=1; break
        if x is None: x=C[-1]; j=n
        T2=T[min(j,n-1)]; dd=(T2-T[i+1]).days; out.append((T[i+1],(x-e-e*.001-e*SW*dd/365)/(e-st_),dd,k*A[i]/e)); i=max(j,i+1)
    return pd.DataFrame(out,columns=['t','R','d','s'])
c=s.Close; hh=lambda d,n:(d.Close>d.High.rolling(n).max().shift())
F={'plata sola >SMA200':c>c.rolling(200).mean(),'oro >SMA200':gc>gc.rolling(200).mean(),'oro >SMA50':gc>gc.rolling(50).mean(),'los dos >SMA200':(c>c.rolling(200).mean())&(gc>gc.rolling(200).mean())}
for f,m in F.items():
    for p in(20,55):
        for ex in(10,20,40):
            for k in(2,3): print(f,p,ex,k,'|',st(don(s,(hh(s,p)&m).values,p,ex,k)))
# rotura del oro -> compra plata
for p in(20,55): print('rotura del ORO, compra plata',p,st(don(s,(hh(g,p)&F['oro >SMA200']).values,p,20,2)))
# hora de entrada USTEC: precio H1 a las 01,02,03,10 h del servidor
x=mt5_h1('USTEC_H1.csv.gz'); x=x[x.index>='2016-02-01']; loc=(x.index.tz_convert('America/New_York')+pd.Timedelta(hours=7)).tz_localize(None)
b=ic('NAS100'); b=b[b.index>='2016-02-01']
for h in(1,2,3,9,17):
    y=x[(loc.hour>=h)]; l2=loc[loc.hour>=h]; o=y.groupby(l2.normalize()).Open.first(); d=b.copy(); d['Open']=o.reindex(d.index).fillna(d.Open); print('USTEC entrada/salida',h,'h servidor',st(test(d,'NAS100','rsi',(15,3))))
