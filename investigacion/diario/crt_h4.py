# CRT + turtle soup en H4: vela A marca el rango; una de las siguientes barre su extremo y cierra dentro; entrada a la apertura siguiente, stop tras la mecha, objetivo el extremo opuesto
import sys,glob,itertools,pandas as pd,numpy as np
sym=sys.argv[1]; P={'XAUUSD':('7e1d8382',.27,.1),'US500':('01edcc76',.5,.1),'NAS100':('402b18da',1.2,.1),'BTCUSD':('2530c34d',10,1)}; fid,C,PIP=P[sym]
d=pd.read_csv(glob.glob(f'/root/.claude/uploads/*/{fid}-*.csv')[0],sep='\t'); d.columns=[x.strip('<>') for x in d.columns]; d.index=pd.to_datetime(d.DATE+' '+d.TIME)
k=d.groupby(d.index.normalize()).OPEN.transform('size'); d=d[d.index>=d.index[(k>=5).values][0]]; o,h,l,c=(d[x].values.astype(float) for x in('OPEN','HIGH','LOW','CLOSE')); n=len(d); T=pd.Timestamp('2022-11-01'); Y=(d.index[-1]-d.index[0]).days/365.25
at=pd.Series(h-l).rolling(30).mean().shift().values; hr=d.index.hour.values
smt={}
if sym=='XAUUSD':                                            # SMT: oro no supera su maximo de 12 velas anteriores pero la plata si (o al reves)
    a=pd.read_csv('data/ic/XAGUSD_M15.csv',index_col=0); a.index=(pd.to_datetime(a.index,utc=True).tz_convert('America/New_York').tz_localize(None)+pd.Timedelta(hours=7)); g=a.resample('4h').agg({'High':'max','Low':'min'}).reindex(d.index); sh,sl=g.High.values,g.Low.values
def seg(z):
    R=z.R; f=lambda g:f'{len(g):4d} {100*(g>0).mean():3.0f}% {g.mean():+.3f} t{g.mean()/g.std()*len(g)**.5:+.1f}' if len(g)>9 else f'{len(g)} -'
    return f'antes nov22 [{f(R[z.t<T])}] despues [{f(R[z.t>=T])}] todo [{f(R)}] {len(z)/Y:.0f} op/anio, stop {z.rk.median()/PIP:.0f} pips, {z.pip.sum()/Y:+.0f} pips/anio'
def senales(sd,big,esp):
    H,L_,O,K=(h,l,o,c) if sd<0 else (-l,-h,-o,-c); E=[]; fv=[]
    for i in range(40,n-1):
        if H[i]<L_[i-2]: fv.append((H[i],L_[i-2],i))          # FVG en contra por encima
        for j in range(1,esp+1):
            a=i-j
            if H[a]-L_[a]<big*at[a]: continue
            if j>1 and H[a+1:i].max()>H[a]: continue
            if j>1 and L_[a+1:i].min()<L_[a]: continue
            if H[i]>H[a] and L_[a]<K[i]<H[a]:
                key=any(z0<=H[i]<=z1+.1*at[i] and (H[q+1:i].max() if q+1<i else -1e18)<z1 for z0,z1,q in fv[-25:] if q<i)
                s=None
                if sym=='XAUUSD' and not np.isnan(sh[i-12:i+1]).any():
                    X=sh if sd<0 else -sl; s=(H[i]<H[i-12:i-1].max() and X[i]>X[i-12:i-1].max()) or (H[i]>H[i-12:i-1].max() and X[i]<X[i-12:i-1].max())
                E.append((i,a,key,s)); break
    return E,(H,L_,O,K)
def corre(E,M,obj,mx,filt):
    H,L_,O,K=M; out=[]; lib=0
    for i,a,key,s in E:
        if i<lib or not filt(i,key,s): continue
        e=O[i+1]; st=H[i]+.05*at[i]; rk=st-e; tp={'mitad':(H[a]+L_[a])/2,'rango':L_[a],'opuesta':L_[i-18:i+1].min()}[obj]
        if rk<=2*C or e-tp<.5*rk: continue
        f=min(n-1,i+mx); r=None
        for j in range(i+1,f+1):
            if H[j]>=st: r=-max(1,(O[j]-e)/rk); break
            if L_[j]<=tp: r=(e-tp)/rk; break
        if r is None: r=(e-K[f])/rk; j=f
        r-=C/rk; out.append((d.index[i+1],r,rk,r*rk/PIP)); lib=j
    return pd.DataFrame(out,columns='t R rk pip'.split())
F={'todas':lambda i,k,s:True,'nivel clave (FVG)':lambda i,k,s:k,'vela de NY':lambda i,k,s:hr[i]==16,'SMT':lambda i,k,s:bool(s),'FVG+SMT':lambda i,k,s:k and bool(s)}
print('##',sym,d.index[0].date(),d.index[-1].date()); tot=[]
for sd in(-1,1):
    for big,esp in((1,1),(1,6),(1.5,6)):
        E,M=senales(sd,big,esp)
        for obj,mx,(fn,f) in itertools.product(('mitad','rango','opuesta'),(12,60),F.items()):
            if 'SMT' in fn and sym!='XAUUSD': continue
            z=corre(E,M,obj,mx,f)
            if len(z)<20: continue
            a,b=z.R[z.t<T],z.R[z.t>=T]; t=z.R.mean()/z.R.std()*len(z)**.5; tot.append((t,a.mean(),b.mean(),z.R.mean(),sd,big,esp,obj,mx,fn))
            if big==1.5 and obj!='mitad' and mx==60: print('venta ' if sd<0 else 'compra',f'{obj:8s}{fn:18s}',seg(z))
t=pd.DataFrame(tot,columns='t a b R sd big esp obj mx filtro'.split()); print('variantes',len(t),'positivas',(t.R>0).sum(),'media %.3f'%t.R.mean(),'pasan t>=2 y ambos periodos',((t.t>=2)&(t.a>0)&(t.b>0)).sum()); print(t.sort_values('t',ascending=False).head(3).round(2).to_string(index=False))
