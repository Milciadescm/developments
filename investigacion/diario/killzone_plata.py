import sys
import sys,numpy as np,pandas as pd,itertools
sym=sys.argv[1]; R0={'XAUUSD':10,'XAGUSD':.5,'US500':10,'NAS100':50,'BTCUSD':500}[sym]; C={'XAUUSD':.27,'XAGUSD':.03,'US500':.5,'NAS100':1.2,'BTCUSD':10}[sym]; PIP={'XAUUSD':.1,'XAGUSD':.01,'US500':.1,'NAS100':.1,'BTCUSD':1}[sym]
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

def bot(side,nivel,ret,stop,obj,dias,h1f):
    H,Lw=(h,l) if side<0 else (-l,-h); O,K=(o,c) if side<0 else (-o,-c); out=[]; lib=0
    for q,(pa,pb,i0,i1) in enumerate(A):
        if i0<700: continue
        x=hr[i0:i1]; w=i0+np.where((x>=9.5)&(x<11))[0]; pre=i0+np.where((x>=8.5)&(x<9.5))[0]
        if len(w)<5 or len(pre)<3: continue
        a,b=w[0],w[-1]; am=H[a:b+1].max(); niv={'pre':H[pre].max(),'dia':H[i0:a].max(),'PDH':H[pa:pb].max()}[nivel]
        if not (am>niv and K[b]<niv): continue                     # barrida fallida dentro de 9:30-11:00
        fig=lambda z:(np.floor(z/R0)*R0 if side<0 else -np.ceil(z/R0)*R0)
        lo=Lw[a+int(np.argmax(H[a:b+1])):b+1].min(); TP={'hoy':fig(o[i0]),'ayer':fig(o[pa]),'amlow':Lw[a:b+1].min(),'2R':None}[obj]
        for i in range(max(b+1,lib),i1-1):
            if hr[i]>=16 or hr[i]<11: break
            if H[i]>=am: break                                      # supera el maximo de NYAM: idea anulada
            e_=lo+ret*(am-lo)                                       # limitada en el rebote
            if hr[i]<h1f: lo=min(lo,Lw[i]); continue
            if H[i]<e_: lo=min(lo,Lw[i]); continue
            e_=max(e_,O[i]); rk=(am+.25*at[i]-e_) if stop=='am' else float(stop)*at[i]; st=e_+rk; tp=e_-2*rk if TP is None else TP
            if rk<=2*C or (e_-tp)/rk<1: break
            fi=min(A[min(q+dias,len(A)-1)][3],len(d))
            if H[i]>=st: R=-1; k=i
            else:
                for k in range(i+1,fi):
                    if H[k]>=st: R=-max(1,(O[k]-e_)/rk); break
                    if Lw[k]<=tp: R=(e_-tp)/rk; break
                else: k=fi-1; R=(e_-K[k])/rk
            out.append((d.index[i],R-C/rk,rk,(e_-tp)/rk,e_-tp,R>0 and Lw[i+1:k+1].min()<=tp,q)); lib=k+1; break
    return pd.DataFrame(out,columns='t R rk rr dist tp dia'.split())

def pr(n,z):
    g=z.R; print(f'{n:40s} n {len(z)} gana {100*(g>0).mean():.0f}% R {g.mean():+.3f} t {g.mean()/g.std()*len(g)**.5:+.2f} | 1a {g[z.t<T].mean():+.2f} 2a {g[z.t>=T].mean():+.2f} | stop {z.rk.median()/PIP:.0f} pips')
for ret in(.7,.79,.85):
    for ob in('ayer','hoy','2R'): pr(f'{sym} venta {ret} {ob}',bot(-1,'pre',ret,'am',ob,0,11))
pr(sym+' compra .79 ayer',bot(1,'pre',.79,'am','ayer',0,11))
