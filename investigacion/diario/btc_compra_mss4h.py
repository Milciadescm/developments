import pandas as pd,numpy as np
S='/tmp/claude-0/s/006726243663/scratchpad/'; d=pd.read_pickle(S+'btc_h1.pkl'); P=d.c.iloc[-1]; SL,E,TP=45990.10,46852.69,50301.49
print('desde 1-ene 12:00 UTC min/max',d['2027-01-01 12:00':].l.min(),d['2027-01-01 12:00':].h.max())
D=d.resample('1D').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna(); m=D.c.rolling(200).mean()
print('max hist',D.h.max(),D.h.idxmax().date(),'minimo desde entonces',D.l[D.h.idxmax():].min(),D.l[D.h.idxmax():].idxmin().date(),'| media200',round(m.iloc[-1]),'precio',P, '| cierre 2026',round(D.c['2026-12-31']),'inicio 2026',round(D.o['2026-01-01']))
W=d.resample('W-MON',label='left',closed='left').agg({'o':'first','h':'max','l':'min','c':'last'}); 0 and print(W.tail(10).round(0).to_string())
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

mk=al&(fromhi<-.07)&(fromhi>-.13)&(c<ma)
# MSS bajista de 4h: cierre 4h bajo el minimo de las 18 velas previas (3 dias), y FVG bajista sin llenar por encima

Q=d.resample('4h').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna(); H4,L4,C4=Q.h.values,Q.l.values,Q.c.values; pos=np.searchsorted(d.index.values,Q.index.values); T4=Q.index
m4=m.reindex(Q.index.normalize()-pd.Timedelta(days=1)).values
lo18=pd.Series(L4).rolling(18).min().shift().values
def casos(baj):
    ev=[];last=-99
    for i in range(1300,len(Q)-1):
        # MSS en alguna de las ultimas 6 velas, FVG bajista formado en ellas y sin tocar; rebote aun no llega
        if i-last<12: continue
        mss=any(C4[j]<lo18[j] for j in range(i-5,i+1))
        if not mss: continue
        z=None
        for j in range(i,i-6,-1):
            if H4[j]<L4[j-2] and (j==i or H4[j+1:i+1].max()<H4[j]+.0*C4[i]): z=(H4[j],L4[j-2]); break
        if z is None or C4[i]<=L4[i] or C4[i]>=z[0]: continue
        if baj and not C4[i]<m4[i]: continue
        ev.append((i,z)); last=i
    return ev
for baj in(0,1):
    ev=casos(baj); print('MSS bajista 4h + FVG encima'+(' + bajo media200' if baj else ''),'casos',len(ev))
    for nm in('borde','medio','lleno','suyo'):
        R=[];Hh=[];TT=[];RR=[]
        for i,z in ev:
            e=C4[i]; k=pos[i]+4
            if k+2>=n: continue
            st=e*(1-sp); t={'borde':z[0],'medio':sum(z)/2,'lleno':z[1],'suyo':e*(1+tp)}[nm]
            if (t-e)/e<.003: continue
            r=None
            for j in range(k,min(n,k+14*24)):
                if l[j]<=st: r=-1;hh=0;break
                if h[j]>=t: r=(t-e)/(e*sp);hh=1;break
            if r is None: r=(c[min(n,k+14*24)-1]-e)/(e*sp);hh=0
            R.append(r-COST/sp);Hh.append(hh);TT.append(T4[i]);RR.append((t-e)/(e*sp))
        R=np.array(R);Hh=np.array(Hh);g=pd.DatetimeIndex(TT)>='2022-01-01'
        print(f'  objetivo {nm:6s} n {len(R)} RR med {np.median(RR):.1f} toca {100*Hh.mean():.0f}% R {R.mean():+.2f} t {R.mean()/R.std()*len(R)**.5:+.2f} | 2022+ n {g.sum()} toca {100*Hh[g].mean():.0f}% R {R[g].mean():+.2f}')
    z14=np.array([c[min(n-1,pos[i]+4+14*24)]/C4[i]-1 for i,_ in ev if pos[i]+4+14*24<n]); print('  a 14 dias sin stop: sube %.0f%% media %+.1f%%'%(100*(z14>0).mean(),100*z14.mean()))
