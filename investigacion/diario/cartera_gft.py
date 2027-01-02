import sys,os,pickle,numpy as np,pandas as pd; sys.path.insert(0,'/home/user/developments'); os.chdir('/home/user/developments')
from fibfvg.v2_eval import step
from fibfvg import retiros
S='/tmp/claude-0/s/006726243663/scratchpad'; ops=pickle.load(open(S+'/ops.pkl','rb')); u=lambda x:pd.Timestamp(x,tz='UTC'); A=u('2022-11-01'); Y=(u('2026-12-05')-A).days/365.25
cal=pd.bdate_range('2022-11-01','2026-12-04'); st0=pd.date_range('2022-11-01','2025-12-01',freq='MS')
def finde(t): z=t.tz_convert('America/New_York'); return z.dayofweek==5 or(z.dayofweek==4 and z.hour>=8) or(z.dayofweek==6)
for nom,w in((str(w),w) for w in(dict(USTEC=.5),dict(USTEC=.4,ORO=.4),dict(USTEC=.4,ORO=.4,BTC=.19),dict(USTEC=.3,ORO=.35,BTC=.34),dict(USTEC=.3,ORO=.3,BTC=.3),dict(USTEC=.35,ORO=.35,BTC=.25),dict(USTEC=.5,ORO=.49))):
    ab=[]; rows={}; Rs=[]
    for t,k,R,mr,x in sorted(ops):
        if t<A or w.get(k,0)==0 or(k=='BTC' and finde(t)): continue
        ab=[z for z in ab if z[0]>t]
        if sum(z[1] for z in ab)+w[k]>.999: continue
        ab.append((x,w[k])); f=x.tz_convert(None).normalize(); f=cal[min(cal.searchsorted(f),len(cal)-1)]; rows[f]=rows.get(f,0)+R*w[k]*1000; Rs.append((t,R))
    d=pd.Series(rows).sort_index().reindex(cal,fill_value=0.); e=d.cumsum(); q=pd.Series([z[1] for z in Rs],index=[z[0] for z in Rs])
    fu=retiros.una_cuenta(d,'colchon1000',cal[0]); v=[retiros.una_cuenta(d[d.index<a+pd.Timedelta(days=365)],'colchon1000',a) for a in st0]
    print('GFT',nom,'n/a %.0f R %+.3f t %.2f antes %+.2f desp %+.2f'%(len(q)/Y,q.mean(),q.mean()/q.std()*len(q)**.5,q[:'2025-08-18'].mean(),q['2025-08-19':].mean()),'dd %.1f%% peor dia %.2f%%'%((e.cummax().clip(lower=0)-e).max()/1000,d.min()/1000),'total',round(e.iloc[-1]),'retiros',fu['pagos'],'quemada',fu['quemada'],'| 12m con retiro',sum(z['total']>0 for z in v),'de',len(v),'quemadas',sum(bool(z['quemada']) for z in v))
