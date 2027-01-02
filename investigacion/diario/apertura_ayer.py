import sys,numpy as np,pandas as pd,itertools
sym=sys.argv[1]; R0={'XAUUSD':10,'US500':10,'NAS100':50,'BTCUSD':500}[sym]; C={'XAUUSD':.27,'US500':.5,'NAS100':1.2,'BTCUSD':10}[sym]; PIP={'XAUUSD':.1,'US500':.1,'NAS100':.1,'BTCUSD':1}[sym]
d=pd.read_csv(f'data/ic/{sym}_M15.csv',index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_convert('America/New_York'); d=d[~d.index.duplicated()].sort_index(); d=d[d.index>='2022-10-01']
day=(d.index+pd.Timedelta(hours=6)).normalize().tz_localize(None); o,h,l,c=[d[k].values for k in('Open','High','Low','Close')]; u,ini=np.unique(day.values,return_index=True); fin=np.r_[ini[1:],len(d)]
ok=[i for i in range(len(u)) if fin[i]-ini[i]>=40]; hr=d.index.hour.values+d.index.minute.values/60; at=pd.Series(np.maximum(h-l,0)).rolling(96*5).mean().values
A=[]
for a,b in zip(ok[:-1],ok[1:]): A.append((ini[a],fin[a],ini[b],fin[b]))
def run(side,niv,conf,dias,obj,rr,ses,stopb=.25):
    S=side; H,L=(h,l) if S<0 else (-l,-h); O,K=(o,c) if S<0 else (-o,-c); out=[]; libre=0
    for q,(pa,pb,i0,i1) in enumerate(A):
        if i0<500: continue
        po=o[pa]; pdh=H[pa:pb].max(); j=None
        if obj=='open': tp=po
        elif obj=='fig': tp=(np.floor if S<0 else np.ceil)(po/R0)*R0          # numero redondo mas alla de la apertura
        else: tp=(np.ceil if S<0 else np.floor)(po/R0)*R0                       # numero redondo antes de la apertura
        TP=tp if S<0 else -tp; asia=None; bar=False; top=-1e18
        for i in range(max(i0,libre),i1-1):
            x=hr[i]
            if asia is None and 0<=x<9: asia=H[i0:i].max() if i>i0+4 else None
            lv=pdh if niv=='PDH' else asia if niv=='ASIA' else (H[max(0,i-20*4):i-4].max() if niv=='20h' else None)
            if lv is None: continue
            if H[i]>lv and not bar: bar=True; niv0=lv; top=H[i]; t0=i
            if bar: top=max(top,H[i])
            if not bar: continue
            if i-t0>16: bar=False; continue
            sig=K[i]<niv0 if conf=='cierre' else (K[i]<L[max(0,t0-4):t0+1].min() and K[i]<niv0)
            if not sig: continue
            if ses and not 8<=x<12: continue
            e=O[i+1]; st=top+stopb*at[i]; rk=st-e; bar=False
            if rk<=2*C or (e-TP)/rk<rr or rk>12*at[i]: continue
            fi=A[min(q+dias,len(A)-1)][3]; r=None
            for k in range(i+1,min(fi,len(d))):
                if H[k]>=st: r=-max(1,(O[k]-e)/rk) if k>i+1 else -1; break
                if L[k]<=TP: r=(e-TP)/rk; break
            else: k=min(fi,len(d))-1; r=(e-K[k])/rk
            out.append((d.index[i+1],r-C/rk,rk,(e-TP)/rk,(e-TP),r>0 and L[i+1:k+1].min()<=TP,q)); libre=k+1; break
    return pd.DataFrame(out,columns='t R rk rr dist tp dia'.split())
T=pd.Timestamp('2025-08-19',tz='America/New_York'); Y=4.1
def res(z):
    if len(z)<15: return None
    g=z.R; return dict(n=len(z),anio=round(len(z)/Y),gana=round(100*(g>0).mean()),tp=round(100*z.tp.mean()),rr=round(z.rr.median(),1),R=round(g.mean(),3),t=round(g.mean()/g.std()*len(g)**.5,2),h1=round(g[z.t<T].mean(),3),h2=round(g[z.t>=T].mean(),3),stop=round(z.rk.median()/PIP),pips=round((g*z.rk).mean()/PIP))
if __name__=='__main__':
    # dato base: dia siguiente que toca la apertura del dia anterior
    a=[];
    for q,(pa,pb,i0,i1) in enumerate(A):
        up=c[pb-1]>o[pa]; f5=A[min(q+4,len(A)-1)][3]; F=(l if up else -h); G=o[pa] if up else -o[pa]; a.append((up,abs(c[pb-1]-o[pa])/(h[pa:pb].max()-l[pa:pb].min()),F[i0:i1].min()<=G,F[i0:f5].min()<=G))
    a=pd.DataFrame(a,columns='up dist hoy cinco'.split()); print(sym,'dias',len(a)); print(a.groupby(['up',pd.cut(a.dist,[0,.25,.5,.75,1])],observed=True)[['hoy','cinco']].agg(['mean','size']).round(2).iloc[:,[0,2,3]].to_string())
    F=[]
    for s in(-1,1):
        for p in itertools.product(('PDH','ASIA','20h'),('cierre','mss'),(0,2,4),('fig','open'),(1,2),(False,True)):
            z=run(s,*p); r=res(z)
            if r: F.append(dict(lado='venta' if s<0 else 'compra',niv=p[0],conf=p[1],dias=p[2],obj=p[3],rrmin=p[4],ny=p[5],**r))
    F=pd.DataFrame(F); F.to_pickle(f'/tmp/claude-0/s/006726243663/scratchpad/pdo_{sym}.pkl')
    for s,g in F.groupby('lado'):
        print(s,'variantes',len(g),'positivas',(g.R>0).sum(),'media R',g.R.mean().round(3)); print(g.sort_values('t',ascending=False).head(5).to_string(index=False)); print(' elegida solo con la 1a mitad:'); print(g[g.n>=40].sort_values('h1',ascending=False).head(3).to_string(index=False))
