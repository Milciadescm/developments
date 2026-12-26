import sys,os; S='/tmp/claude-0/s/006726243663/scratchpad'; sys.path[:0]=[S+'/sim',S]; from d1 import *; os.chdir(S+'/sim'); import dia
CW=os.getcwd
def ea(*a,**k):
    os.chdir(S+'/sim'); return dia.ea(*a,**k)
def I(s): os.chdir('/home/user/developments'); return ic(s)
def Lg(s): os.chdir('/home/user/developments'); d=load_long(s); d.index=d.index.tz_localize(None); return d
X={}
for s in('NAS100','US500'): d=I(s); X[s]=ea(d,d,1,3,s)
d=Lg('XAGUSD'); g=Lg('XAUUSD').reindex(d.index).ffill().bfill(); X['XAGUSD']=ea(d,g,0,2,'XAGUSD')
os.chdir(S+'/largo')
from fibfvg.largo import ampliar; ampliar("2018-01-01","2026-12-05")
from fibfvg import ultimate_real as U,retiros
from fibfvg.v2_eval import step
from fibfvg.config import SYMBOLS
o0=[o for o in U.todas() if o[1] in('BSLbtc','AMDoro')]
u=lambda x:pd.Timestamp(x,tz='UTC')
ops=[(o[0],{'BSLbtc':'BTC','AMDoro':'ORO'}[o[1]],o[2],o[3],o[0]+pd.Timedelta(hours=8 if o[1]=='AMDoro' else 24)) for o in o0]
for s,n in(('NAS100','USTEC'),('US500','US500'),('XAGUSD','PLATA')):
    for t in X[s].itertuples(): ops.append((t.t.tz_localize('UTC'),n,t.R,t.stop*SYMBOLS[s].contract*.01,t.t.tz_localize('UTC')+pd.Timedelta(days=max(t.d,.5))))
ops.sort(key=lambda o:o[4]); A=u('2022-11-01'); Y=(u('2026-12-05')-A).days/365.25
W=dict(USTEC=3,US500=3,PLATA=1,ORO=.5,BTC=4.5)
print('ops/año',{k:round(sum(o[1]==k and o[0]>=A for o in ops)/Y,1) for k in W})
def sim(w,ini,a=A,orden=None):
    b=pk=ini; dd=0; n=0; s=dict(losses=0,peak=ini); an={}
    for t,k,R,mr,x in ops:
        if a<=t and w.get(k,0)>0 and not(k=='ORO' and b<5000):
            nb=step(b,R,mr,w[k]/100,s); n+=nb!=b; b=nb; pk=max(pk,b); dd=max(dd,1-b/pk); an[x.year]=round(b)
    return b,dd,n,an
for ini in(2500,100000):
    for nom,w in(('5 bots',W),('4 sin plata',{**W,'PLATA':0}),('oro+btc',dict(ORO=.5,BTC=4.5)),('5 bots oro 1%',{**W,'ORO':1})):
        b,dd,n,an=sim(w,ini); print(ini,nom,round(b),'%.1f%%/a'%(100*((b/ini)**(1/Y)-1)),'dd %.1f%%'%(100*dd),'ops/a %.0f'%(n/Y),an)
    for k in W: b,dd,n,an=sim({k:W[k]},ini); print('   solo',k,round(b),'dd %.1f%%'%(100*dd),n)
# R semanales t de la cartera
sub=[o for o in ops if o[0]>=A]; r=pd.Series([o[2]*W[o[1]] for o in sub],index=[o[4] for o in sub]).resample('ME').sum(); print('cartera mensual t %.2f meses+ %.0f%% antes %.2f desp %.2f'%(r.mean()/r.std()*len(r)**.5,100*(r>0).mean(),r[:'2025-08'].mean(),r['2025-09':].mean()))
# GFT
cal=pd.bdate_range('2022-11-01','2026-12-04'); st0=pd.date_range('2022-11-01','2025-12-01',freq='MS')
def finde(t): z=t.tz_convert('America/New_York'); return z.dayofweek==5 or(z.dayofweek==4 and z.hour>=8) or(z.dayofweek==6)
for nom,w in(('ORO .5',dict(ORO=.5)),('ORO .75',dict(ORO=.75)),('ORO .9',dict(ORO=.9)),('ORO .5+BTC .45',dict(ORO=.5,BTC=.45)),('ORO .75+BTC .75',dict(ORO=.75,BTC=.75))):
    ab=[]; rows={}; Rs=[]
    for t,k,R,mr,x in sorted(ops):
        if t<A or w.get(k,0)==0 or(k=='BTC' and finde(t)): continue
        ab=[z for z in ab if z[0]>t]
        if sum(z[1] for z in ab)+w[k]>.999: continue
        ab.append((x,w[k])); f=x.tz_convert(None).normalize(); f=cal[min(cal.searchsorted(f),len(cal)-1)]; rows[f]=rows.get(f,0)+R*w[k]*1000; Rs.append((t,R))
    d=pd.Series(rows).sort_index().reindex(cal,fill_value=0.); e=d.cumsum(); q=pd.Series([z[1] for z in Rs],index=[z[0] for z in Rs])
    fu=retiros.una_cuenta(d,'colchon1000',cal[0]); v=[retiros.una_cuenta(d[d.index<a+pd.Timedelta(days=365)],'colchon1000',a) for a in st0]
    print('GFT',nom,'n/a %.0f R %+.3f t %.2f antes %+.2f desp %+.2f'%(len(q)/Y,q.mean(),q.mean()/q.std()*len(q)**.5,q[:'2025-08-18'].mean(),q['2025-08-19':].mean()),'dd %.1f%% peor dia %.2f%%'%((e.cummax().clip(lower=0)-e).max()/1000,d.min()/1000),'total',round(e.iloc[-1]),'retiros',fu['pagos'],'quemada',fu['quemada'],'| 12m con retiro',sum(z['total']>0 for z in v),'de',len(v),'quemadas',sum(bool(z['quemada']) for z in v))
# plata abierta
print(X['XAGUSD'].tail(4))
print('=== PROY')
rng=np.random.default_rng(27); N=3000
for nom,d0 in(('base',A),('prudente (BTC desde 2018, indices desde 2013)',u('2013-01-01'))):
    G={}
    for k in('USTEC','US500','ORO','BTC'):
        v=[o for o in ops if o[1]==k and o[0]>=(d0 if k!='ORO' else A)]; v0=max(min(o[0] for o in v),d0); G[k]=(np.array([(o[2],o[3]) for o in v]),len(v)/((u('2026-12-05')-v0).days/30.44))
    B=np.zeros((N,5));D=np.zeros(N)
    for p in range(N):
        b=pk=2500.;dd=0;s=dict(losses=0,peak=b)
        for m in range(60):
            L=[(k,*G[k][0][i]) for k in G for i in rng.integers(len(G[k][0]),size=rng.poisson(G[k][1]))]; rng.shuffle(L)
            for k,R,mr in L:
                if k=='ORO' and b<5000: continue
                b=step(b,float(R),float(mr),W[k]/100,s); pk=max(pk,b); dd=max(dd,1-b/pk)
            if m%12==11:B[p,m//12]=b
        D[p]=dd
    print(nom,[tuple(int(z) for z in np.percentile(B[:,i],(5,50,95))) for i in range(5)],'dd med %.0f p95 %.0f'%(100*np.median(D),100*np.percentile(D,95)),'pierde a 1 año %.0f%%'%(100*(B[:,0]<2500).mean()))
