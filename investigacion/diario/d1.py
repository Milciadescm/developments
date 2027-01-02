import os,sys,numpy as np,pandas as pd
sys.path.insert(0,'/home/user/developments'); os.chdir('/home/user/developments')
from fibfvg.longhold import load_long
from fibfvg.largo import mt5_h1
COST=dict(NAS100=.00012,US500=.00015,XAGUSD=.0010); SW=.06
def ic(s):
    x=mt5_h1({'NAS100':'USTEC_H1.csv.gz','US500':'US500_H4.csv.gz'}[s]) if s!='XAGUSD' else None
    if x is None:
        x=pd.read_csv(f'data/ic/{s}_M15.csv',index_col=0,parse_dates=True)[['Open','High','Low','Close']]
    i=(x.index.tz_convert('America/New_York')+pd.Timedelta(hours=7)).tz_localize(None).normalize()
    d=x.groupby(i).agg(dict(Open='first',High='max',Low='min',Close='last')); return d[d.index.dayofweek<5]
def rsi(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); v=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+u/v.replace(0,1e-12))
def test(d,sym,rule,p):
    O,H,L,C=(d[k].values for k in('Open','High','Low','Close')); n=len(C); c=d.Close
    tr=pd.concat([d.High-d.Low,(d.High-c.shift()).abs(),(d.Low-c.shift()).abs()],axis=1).max(axis=1); A=tr.ewm(alpha=1/20,adjust=False).mean().values
    m200=c.rolling(200).mean().values; T=d.index; out=[]
    if rule=='rsi': r=rsi(c,2).values; m5=c.rolling(5).mean().values; sig=(C>m200)&(r<p[0])
    if rule=='don': hh=d.High.rolling(p[0]).max().shift().values; ll=d.Low.rolling(p[1]).min().shift().values; sig=(C>hh)&(C>m200)
    if rule=='ibs': ib=((c-d.Low)/(d.High-d.Low).replace(0,np.nan)).values; sig=(ib<p[0])&(C>m200)
    i=200
    while i<n-1:
        if not sig[i]: i+=1; continue
        e=O[i+1]; st=e-p[-1]*A[i]; r0=e-st; x=None
        for j in range(i+1,n):
            if L[j]<=st: x=min(O[j],st) if j>i+1 else st; break
            if j<n-1 and ((rule=='rsi' and C[j]>m5[j]) or (rule=='don' and C[j]<ll[j]) or (rule=='ibs' and C[j]>H[j-1])): x=O[j+1]; j+=1; break
        if x is None: break
        days=max((T[j]-T[i+1]).days,0); out.append((T[i+1],(x-e-e*COST[sym]-e*SW*days/365)/r0,days,r0/e)); i=max(j,i+1) if rule=='don' or True else i
        i=max(i,j)
    return pd.DataFrame(out,columns=['t','R','d','s'])
def st(x):
    if len(x)<10: return 'n %d'%len(x)
    r=x.R; f=lambda q:'%+.2f(%d)'%(q.mean(),len(q)) if len(q) else '-'
    eq=(1+.01*r).cumprod(); dd=(1-eq/eq.cummax().clip(lower=1)).max(); y=(x.t.max()-x.t.min()).days/365.25
    pf=r[r>0].sum()/-r[r<0].sum()
    return f"n {len(r)} ({len(r)/y:.0f}/a) R {r.mean():+.3f} t {r.mean()/r.std()*len(r)**.5:.2f} win {100*(r>0).mean():.0f} PF {pf:.2f} <2016 {f(r[x.t<'2016'])} 16-25 {f(r[(x.t>='2016')&(x.t<'2025-08-19')])} desp {f(r[x.t>='2025-08-19'])} | 1%: {100*(eq.iloc[-1]**(1/y)-1):.1f}%/a dd {100*dd:.1f}% dias {x.d.mean():.0f}"
if __name__=='__main__':
    G=dict(rsi=[(5,3),(10,3),(15,3),(10,2),(10,4)],ibs=[(.2,3),(.1,3),(.3,3),(.2,2)],don=[(20,10,2),(55,20,2),(55,20,3),(100,50,3),(20,20,2)])
    for s in('NAS100','US500','XAGUSD'):
        a=load_long(s); a.index=a.index.tz_localize(None); b=ic(s)
        print('=====',s,a.index[0].date(),a.index[-1].date(),'IC',b.index[0].date())
        for r in G:
            for p in G[r]: print(r,p,'LARGO',st(test(a,s,r,p))); print('          IC   ',st(test(b,s,r,p)))
    from fibfvg.plans import position_engine; from fibfvg.engines import net_r; from fibfvg.swaps import with_swaps; from fibfvg import longhold
    for s in('NAS100','US500','XAGUSD'):
        for m in('P2 chandelier','P1 run20','Y1 year'):
            try:
                q=position_engine(s,load_long(s),m,start='2006-01-01')
                for z in q: z.plan='Plan 1'
                q=with_swaps(q); x=pd.DataFrame(dict(t=[z.entry_time.tz_localize(None) for z in q],R=[net_r(z) for z in q],d=[(z.exit_time-z.entry_time).days for z in q])).sort_values('t'); print('HOLD',s,m,st(x))
            except Exception as ex: print('HOLD',s,m,repr(ex))
