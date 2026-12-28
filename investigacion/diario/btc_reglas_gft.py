import sys; sys.path.insert(0,'/home/user/developments/investigacion/diario'); sys.path.insert(0,'/home/user/developments')
import os,pandas as pd,numpy as np
from btc_fiel import *
def f(*c): return next(x for x in c if os.path.exists(x))
R='/home/user/developments/'
B=carga(f(R+'data/largo/BTCUSDT_M15.csv',S+'/data/largo/BTCUSDT_M15.csv')); B=B[B.index>='2019-10-01']; I=carga(f(R+'data/ic/BTCUSD_M15.csv',S+'/data/ic/BTCUSD_M15.csv')); spI=I.Spread.values*.01
print('spread IC por trimestre $', pd.Series(spI,I.index).groupby(I.index.year.astype(str)+'Q'+I.index.quarter.astype(str)).median().round(1).to_dict())
def gft(d,z):   # cierre viernes 16:00 NY y sin entradas de fin de semana
    H,L,C=d.High.values,d.Low.values,d.Close.values; out=[]; libre=None
    for t in z.itertuples():
        ts=t.t; mins=ts.hour*60+ts.minute; wd=ts.weekday()
        if wd==5 or(wd==4 and mins>=960) or(wd==6 and mins<1080): continue
        m=d.index.get_loc(ts); e,r,sp=t.e,t.r,t.sp; res=None
        for q in range(m,min(m+96,len(H))):
            x=d.index[q]
            if x.weekday()==4 and x.hour>=16: res=(e-C[q-1]-sp)/r; break
            if H[q]+sp>=e+r: res=-1; break
            if L[q]+sp<=e-2*r: res=2.; break
        if res is None: res=(e-C[q]-sp)/r
        out.append((ts,res,r))
    return pd.DataFrame(out,columns=['t','R','r'])
for n,d,sp in(('Binance',B,None),('IC',I,spI)):
    z=fiel(d,.0003,spcol=sp); z=z[z.t>='2020-01-01']; g=gft(d,z)
    for a,b in(('2020','2026'),('2022-11','2027'),('2025','2027')):
        for k,w in(('real',z),('GFT',g)):
            q=w[(w.t>=a)&(w.t<b)]; 
            if len(q)>5: print(n,a,b,k,'n',len(q),'R %.3f t %.2f'%(q.R.mean(),q.R.mean()/q.R.std()*len(q)**.5),'suma %.1f'%q.R.sum(), 'saldo .25%% %.0f'%(1e5*(1+.0025*q.R.sum())))
    if n=='Binance': print(g[(g.t<'2020-07-15')].round(2).to_string())
    e=1e5;l=0
    for t in z[z.t>='2025'].itertuples():
        w=.03*(.5 if l>=2 else 1); e*=1+w*t.R; l=l+1 if t.R<0 else 0; print(t.t.date(),round(t.R,2),round(e),end=' | ')
    print()
