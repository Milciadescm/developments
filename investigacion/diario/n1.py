import sys,os,numpy as np,pandas as pd; sys.path[:0]=['/home/user/developments']; os.chdir('/home/user/developments')
from fibfvg.largo import mt5_h1
C0=dict(NAS100=.00012,US500=.00015,XAGUSD=.0010,XAUUSD=.00010,BTCUSD=.0005); SPL=pd.Timestamp('2025-08-19')
def m15(s):
    x=pd.read_csv('data/largo/BTCUSDT_M15.csv' if s=='BTCUSD' else f'data/ic/{s}_M15.csv',index_col=0,parse_dates=True)[['Open','High','Low','Close']]; x.index=x.index.tz_convert('America/New_York').tz_localize(None); return x[~x.index.duplicated()]
def st(q,mn=30):
    if len(q)<mn: return None
    r=q.R; y=(q.t.max()-q.t.min()).days/365.25; a=r[q.t<SPL]; b=r[q.t>=SPL]; mid=q.t.min()+(q.t.max()-q.t.min())/2; t=r.mean()/r.std()*len(r)**.5
    e=(1+.005*r).cumprod(); dd=(1-e/e.cummax().clip(lower=1)).max()
    ok=t>=2 and a.mean()>0 and b.mean()>0 and r[q.t<mid].mean()>0 and r[q.t>=mid].mean()>0
    return f"n {len(r)} ({len(r)/y:.0f}/a) R {r.mean():+.3f} t {t:+.2f} win {100*(r>0).mean():.0f} | m1 {r[q.t<mid].mean():+.2f} m2 {r[q.t>=mid].mean():+.2f} antes {a.mean():+.2f} desp {b.mean():+.2f} | dd.5% {100*dd:.1f}"+('  <<< PASA' if ok else '')
def pr(n,q):
    z=st(q); 
    if z: print(n,z,flush=True)
def intradia(s):
    x=m15(s); mi=x.index.hour*60+x.index.minute; x=x[(mi>=570)&(mi<960)]; c=C0[s]; D=[(d,g) for d,g in x.groupby(x.index.normalize()) if len(g)>=20 and d.dayofweek<5]
    dc=pd.Series({d:g.Close.iloc[-1] for d,g in D}); rng=pd.Series({d:g.High.max()-g.Low.min() for d,g in D}).rolling(14).mean().shift(); sma=dc.rolling(20).mean().shift(); sma2=dc.rolling(100).mean().shift(); pc=dc.shift()
    # ORB
    for k in(1,2,4):
      for stp in('opuesto','medio'):
        for f in('todo','tend20'):
          for tg in(None,2):
            o=[]
            for d,g in D:
                hi=g.High.values[:k].max(); lo=g.Low.values[:k].min(); O,H,L,C=(g[z].values for z in('Open','High','Low','Close')); j=next((q for q in range(k,len(g)-2) if C[q]>hi or C[q]<lo),None)
                if j is None: continue
                dr=1 if C[j]>hi else -1
                if f=='tend20' and not (dr*(pc[d]-sma[d])>0): continue
                e=O[j+1]; sl=(lo if dr>0 else hi) if stp=='opuesto' else (hi+lo)/2; r=dr*(e-sl)
                if r<e*c*3: continue
                R=None
                for q in range(j+1,len(g)):
                    if dr*(L[q] if dr>0 else H[q])<=dr*sl: R=-1; break
                    if tg and dr*(H[q] if dr>0 else L[q])>=dr*(e+dr*tg*r): R=tg; break
                if R is None: R=dr*(C[-1]-e)/r
                o.append((g.index[j+1],R-e*c/r))
            pr(f'{s} ORB {15*k}m {stp} {f} tg{tg}',pd.DataFrame(o,columns=['t','R']))
    # zona de ruido (Zarattini): |mov desde apertura| medio de 14 dias por hora
    P=pd.DataFrame({d:pd.Series(np.abs(g.Close.values/g.Open.values[0]-1),index=(g.index-d)) for d,g in D}).T; sg=P.rolling(14).mean().shift()
    for m in(1,1.5):
      for ff in('todo','largo','tend20'):
        for paso in(1,2):
          o=[]
          for d,g in D:
            if d not in sg.index or pd.isna(pc[d]) or pd.isna(rng[d]): continue
            O,H,L,C=(g[z].values for z in('Open','High','Low','Close')); v=sg.loc[d].reindex(g.index-d).values*m; up=max(O[0],pc[d])*(1+v); dn=min(O[0],pc[d])*(1-v); vw=np.cumsum((H+L+C)/3)/np.arange(1,len(g)+1); pos=None; rk=.35*rng[d]
            for q in range(1,len(g)-1):
                if pos:
                    dr,e,t0,sl=pos
                    if dr*(L[q] if dr>0 else H[q])<=dr*sl: o.append((t0,(-rk-e*c)/rk)); pos=None; continue
                if (q+1)%paso: continue
                if pos and ((dr>0 and C[q]<max(up[q],vw[q])) or (dr<0 and C[q]>min(dn[q],vw[q]))): o.append((t0,(dr*(O[q+1]-e)-e*c)/rk)); pos=None
                if not pos and q<len(g)-3:
                    dr=1 if C[q]>up[q] else -1 if C[q]<dn[q] else 0
                    if dr and not(ff=='largo' and dr<0) and not(ff=='tend20' and dr*(pc[d]-sma[d])<=0): e=O[q+1]; pos=(dr,e,g.index[q+1],e-dr*rk)
            if pos: dr,e,t0,sl=pos; x_=-rk if dr*(L[-1] if dr>0 else H[-1])<=dr*sl else dr*(C[-1]-e); o.append((t0,(x_-e*c)/rk))
          pr(f'{s} RUIDO x{m} {ff} paso{15*paso}m',pd.DataFrame(o,columns=['t','R']))
def dips(s):
    x=m15(s); 
    if s=='NAS100':
        h=mt5_h1('USTEC_H1.csv.gz'); h=h[h.index>='2016-02-01']; h.index=h.index.tz_convert('America/New_York').tz_localize(None); src={'H1':h}
    else: src={'H1':x.resample('1h').agg(dict(Open='first',High='max',Low='min',Close='last')).dropna()}
    i=src['H1'].copy(); i.index=i.index+pd.Timedelta(hours=7); i=i[~i.index.duplicated()]; src['H4']=i.resample('4h').agg(dict(Open='first',High='max',Low='min',Close='last')).dropna(); src['H1']=i
    dd=i.resample('1D').agg(dict(Open='first',High='max',Low='min',Close='last')).dropna(); dd=dd[(dd.index.dayofweek<5)|(s=='BTCUSD')]
    for tf,b in src.items():
        O,H,L,C=(b[z].values for z in('Open','High','Low','Close')); c=b.Close; df=c.diff(); u=df.clip(lower=0).ewm(alpha=.5,adjust=False).mean(); v=(-df.clip(upper=0)).ewm(alpha=.5,adjust=False).mean(); rs=(100-100/(1+u/v.replace(0,1e-12))).values
        tr=pd.concat([b.High-b.Low,(b.High-c.shift()).abs(),(b.Low-c.shift()).abs()],axis=1).max(axis=1); A=tr.ewm(alpha=.05,adjust=False).mean().values; m5=c.rolling(5).mean().values; T=b.index; day=T.normalize()
        for ma in(50,200):
          tdd=(dd.Close-dd.Close.rolling(ma).mean()).shift(); trd=tdd.reindex(day,method='ffill').values
          for th in(5,10,20):
            for k in(2,4):
              for lado in('L','LS'):
                o=[]; q=100; n=len(b)
                while q<n-2:
                    dr=1 if (trd[q]>0 and rs[q]<th) else -1 if (lado=='LS' and trd[q]<0 and rs[q]>100-th) else 0
                    if not dr: q+=1; continue
                    e=O[q+1]; r=k*A[q]; sl=e-dr*r; X=None
                    for j in range(q+1,n-1):
                        if dr*(L[j] if dr>0 else H[j])<=dr*sl: X=min(dr*O[j],dr*sl)*dr if j>q+1 else sl; break
                        if dr*(C[j]-m5[j])>0: X=O[j+1]; j+=1; break
                    if X is None: break
                    ng=(day[j]-day[q+1]).days; o.append((T[q+1],(dr*(X-e)-e*C0[s]-e*.06*ng/365)/r)); q=max(j,q+1)
                pr(f'{s} DIP {tf} media{ma} rsi{th} stop{k} {lado}',pd.DataFrame(o,columns=['t','R']))
dict(i=intradia,d=dips)[sys.argv[2]](sys.argv[1])
