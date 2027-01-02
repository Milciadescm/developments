import sys,os,pickle,numpy as np,pandas as pd; sys.path.insert(0,'/home/user/developments'); os.chdir('/home/user/developments')
from fibfvg.v2_eval import step
from fibfvg import retiros
S='/tmp/claude-0/s/006726243663/scratchpad'; ops=pickle.load(open(S+'/ops.pkl','rb')); u=lambda x:pd.Timestamp(x,tz='UTC'); A=u('2022-11-01'); Y=(u('2026-12-05')-A).days/365.25
def sim(w,ini,a=A,orden=None):
    b=pk=ini; dd=0; n=0; s=dict(losses=0,peak=ini); an={}
    for t,k,R,mr,x in ops:
        if a<=t and w.get(k,0)>0 and not(k=='ORO' and b<5000):
            nb=step(b,R,mr,w[k]/100,s); n+=nb!=b; b=nb; pk=max(pk,b); dd=max(dd,1-b/pk); an[x.year]=round(b)
    return b,dd,n,an

print({k:round(sum(o[1]==k and o[0]>=A for o in ops)/Y) for k in('USTEC','US500','ORO','BTC')})
def f(n,w,ini):
    b,dd,m,an=sim(w,ini); print(ini,n,w,round(b),'%.0f%%/a dd %.1f%% ops/a %.0f'%(100*((b/ini)**(1/Y)-1),100*dd,m/Y),an)
for ini in(2500,3000,100000):
    for w in(dict(USTEC=1,US500=3,ORO=.5,BTC=4.5),dict(USTEC=1.5,US500=3,ORO=.5,BTC=4.5),dict(USTEC=2,US500=3,ORO=1,BTC=3),dict(USTEC=2,US500=3,ORO=1,BTC=4.5),dict(USTEC=3,US500=3,ORO=1,BTC=3)): f('',w,ini)
for k,v in dict(USTEC=2,US500=3,ORO=1,BTC=3).items(): f('solo',{k:v},100000)
W=dict(USTEC=2,US500=3,ORO=1,BTC=3); r=pd.Series([o[2]*W[o[1]] for o in ops if o[0]>=A],index=[o[4] for o in ops if o[0]>=A]).resample('ME').sum(); print('mensual t %.2f meses+ %.0f%% peor %.1f%%'%(r.mean()/r.std()*len(r)**.5,100*(r>0).mean(),r.min()),r.groupby(r.index.year).sum().round(0).to_dict())
rng=np.random.default_rng(27); N=1500; G={}
for k in W: v=[o for o in ops if o[1]==k and o[0]>=A]; G[k]=(np.array([(o[2],o[3]) for o in v]),len(v)/Y/12)
for nom,corte in(('base',0),('prudente: mitad de ventaja',.5)):
    B=np.zeros((N,5));D=np.zeros(N); H={k:np.c_[G[k][0][:,0]-corte*G[k][0][:,0].mean(),G[k][0][:,1]] for k in G}
    for p in range(N):
        b=pk=2500.;dd=0;s=dict(losses=0,peak=b)
        for m in range(60):
            L=[(k,H[k][i,0],H[k][i,1]) for k in G for i in rng.integers(len(H[k]),size=rng.poisson(G[k][1]))]
            for i in rng.permutation(len(L)):
                k,R,mr=L[i]
                if k=='ORO' and b<5000: continue
                b=step(b,R,mr,W[k]/100,s); pk=max(pk,b); dd=max(dd,1-b/pk)
            if m%12==11:B[p,m//12]=b
        D[p]=dd
    print(nom,[tuple(int(z) for z in np.percentile(B[:,i],(5,50,95))) for i in range(5)],'dd med %.0f p95 %.0f'%(100*np.median(D),100*np.percentile(D,95)),'pierde 1a %.0f%%'%(100*(B[:,0]<2500).mean()))
