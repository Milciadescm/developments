import pandas as pd,numpy as np
S='/tmp/claude-0/s/006726243663/scratchpad/'; d=pd.read_pickle(S+'btc_h1.pkl'); P=d.c.iloc[-1]; SL,E,TP=45990.10,46852.69,50301.49
print('desde 1-ene 12:00 UTC min/max',d['2027-01-01 12:00':].l.min(),d['2027-01-01 12:00':].h.max())
D=d.resample('1D').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna(); m=D.c.rolling(200).mean()
print('max hist',D.h.max(),D.h.idxmax().date(),'minimo desde entonces',D.l[D.h.idxmax():].min(),D.l[D.h.idxmax():].idxmin().date(),'| media200',round(m.iloc[-1]),'precio',P, '| cierre 2026',round(D.c['2026-12-31']),'inicio 2026',round(D.o['2026-01-01']))
W=d.resample('W-MON',label='left',closed='left').agg({'o':'first','h':'max','l':'min','c':'last'}); print(W.tail(10).round(0).to_string())
# fin de semana frente a la semana
wk=d.copy(); wk['w']=(wk.index.normalize()-pd.to_timedelta(wk.index.dayofweek,unit='D')); a=wk[wk.index.dayofweek<5].groupby('w').agg(o=('o','first'),c=('c','last'),h=('h','max'),l=('l','min')); b=wk[wk.index.dayofweek>=5].groupby('w').agg(o=('o','first'),c=('c','last'),h=('h','max'),l=('l','min')); x=a.join(b,rsuffix='f').dropna()[:-1]; sw=(x.c/x.o-1); sf=(x.cf/x.of-1); nx=sw.shift(-1)
D['r']=(D.h-D.l)/D.o; print('rango diario medio L-V %.2f%% S-D %.2f%%'%(100*D.r[D.index.dayofweek<5].mean(),100*D.r[D.index.dayofweek>=5].mean()),'desde 2024: %.2f %.2f'%(100*D['2024':].r[D['2024':].index.dayofweek<5].mean(),100*D['2024':].r[D['2024':].index.dayofweek>=5].mean()))
def s(g): return f'n {len(g)} sube {100*(g>0).mean():.0f}% media {100*g.mean():+.2f}% t {g.mean()/g.std()*len(g)**.5:+.2f}'
print('fin de semana contrario a la semana: %.0f%% de %d'%(100*((sw*sf)<0).mean(),len(x))); print('tras semana bajista, fin de semana',s(sf[sw<0]),'| desde 2022',s(sf[(sw<0)&(sf.index>='2022')])); print('tras alcista',s(sf[sw>0])); print('todas',s(sf))
mm=m.reindex(x.index,method='ffill')
print('sem siguiente: la semana cambia de signo %.0f%%'%(100*((sw*nx)<0).mean()))
k=sf<0; print('semana siguiente tras fin de semana bajista',s(nx[k].dropna()),'alcista',s(nx[~k].dropna()))
# trade: mismas distancias en % , compra
sp,tp=1-SL/E,TP/E-1; print('stop %.2f%% objetivo %.2f%% RR %.2f, pips %d / %d; acierto de equilibrio %.1f%%'%(100*sp,100*tp,tp/sp,E-SL,TP-E,100*sp/(sp+tp)))
o,h,l,c=(d[q].values for q in 'ohlc'); n=len(d); COST=6.4/E
def sim(i,maxh=24*30):
    e=c[i]; st,t=e*(1-sp),e*(1+tp)
    for j in range(i+1,min(n,i+maxh)):
        if l[j]<=st: return -1-COST/sp,j-i,0
        if h[j]>=t: return tp/sp-COST/sp,j-i,1
    return None
r24=pd.Series(c).pct_change(24).values; fromhi=pd.Series(c/pd.Series(h).rolling(96).max().values-1).values; lo=pd.Series(l).rolling(24*7).min().shift(24).values
ma=m.reindex(d.index,method='ffill').shift(24).values; dow=d.index.dayofweek.values; hr=d.index.hour.values
print('hoy: 24h %.1f%%, desde max 4 dias %.1f%%, bajo min 7 dias previos %s, sobre media200 %s'%(100*r24[-1],100*fromhi[-1],c[-1]<lo[-1],c[-1]>ma[-1]))
def grupo(nm,mask,gap=24):
    R=[];last=-999;T=[];H=[]
    for i in np.where(mask)[0]:
        if i-last<gap or i>n-3: continue
        q=sim(i); last=i
        if q: R.append(q[0]);H.append(q[2]);T.append(d.index[i])
    R=np.array(R);H=np.array(H);T=pd.DatetimeIndex(T); g=T>='2022-01-01'; print(f'{nm:52s} n {len(R):4d} llega al objetivo {100*H.mean():.0f}% R {R.mean():+.2f} t {R.mean()/R.std()*len(R)**.5:+.2f} | desde 2022 n {g.sum()} {100*H[g].mean():.0f}% R {R[g].mean():+.2f}')
al=np.arange(n)>24*200
grupo('cualquier momento',al); grupo('sabado 8 UTC',al&(dow==5)&(hr==8)); cae=al&(fromhi<-.07)&(fromhi>-.13); grupo('7-13% bajo el maximo de 4 dias',cae); grupo('igual y por debajo de media 200',cae&(c<ma)); grupo('igual y por encima de media 200',cae&(c>ma)); grupo('igual, en sabado',cae&(dow==5)); grupo('igual y bajo el minimo de 7 dias',cae&(c<lo))
# FVG bajistas 4h sin llenar: se tocan? zona de arriba 47,350ish y 49,900
Q=d.resample('4h').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna(); print('FVG bajistas 4h recientes:'); 
for i in range(len(Q)-25,len(Q)):
    if Q.h.iloc[i]<Q.l.iloc[i-2]: print(Q.index[i-1],round(Q.h.iloc[i]),'-',round(Q.l.iloc[i-2]),'max posterior',round(Q.h.iloc[i+1:].max()) if i+1<len(Q) else None)
