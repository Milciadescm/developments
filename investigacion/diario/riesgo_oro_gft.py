import pickle,glob,sys,numpy as np,pandas as pd; sys.path.insert(0,'/home/user/developments')
from fibfvg import retiros
S='/tmp/claude-0/s/006726243663/scratchpad'; m=pickle.load(open(S+'/oro_mt5.pkl','rb')); m['t']=pd.to_datetime(m.t)
f=glob.glob('/root/.claude/uploads/*/09651cab*')[0]; raw=open(f,'rb').read(2); x=pd.read_csv(f,sep='\t',encoding='utf-16' if raw in(b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'); x.columns=['t','b','e','d']
T=[];prev=1e5
for _,q in x.groupby((x.b!=x.b.shift()).cumsum()):
    b=q.b.iloc[0]
    if b!=prev: r=(b-prev)/prev*100; q=q[pd.to_datetime(q.t).dt.normalize()==pd.to_datetime(q.t.iloc[0]).normalize()]; T.append((r,max(0,(q.e.max()-prev)/prev*100,r),min(0,(q.e.min()-prev)/prev*100,r)))
    prev=b
T=np.array(T); R=m.R.values; i=np.abs(R[:,None]-T[:,0]).argmin(1); up=np.maximum(T[i,1],np.maximum(R,0)); lo=np.minimum(T[i,2],np.minimum(R,0))
print('ops',len(R),m.t.min().date(),m.t.max().date(),'R %.3f t %.2f'%(R.mean(),R.mean()/R.std()*len(R)**.5),'mitades',R[m.t<'2025-08-19'].mean().round(3),R[m.t>='2025-08-19'].mean().round(3),'peor R %.2f'%R.min())
def cuenta(idx,w,dias=None):   # trailing con equity; devuelve quemada, peor caida, retirado
    b=0.;pk=0.;dd=0.;ret=0.;nr=0;bu=0;last=None
    for j,k in enumerate(idx):
        u,l,r=up[k]*w*1000,lo[k]*w*1000,R[k]*w*1000; d=dias[j] if dias is not None else j*365.25*6.95/319
        if last is None: last=d
        pk=max(pk,b+u); c=min(b+l,b+r); dd=max(dd,pk-c)
        if c<=min(pk-6000,0): return True,dd/1000,ret,nr
        b+=r; pk=max(pk,b); bu+=r>=500
        if d-last>=14 and bu>=5 and .8*b>=3000: q=.8*b-1000; ret+=q; nr+=1; b-=q/.8; pk=max(pk-q/.8,b); bu=0; last=d
    return False,dd/1000,ret,nr
D=((m.t-pd.Timestamp('2020-01-01')).dt.days).values; rng=np.random.default_rng(3); N=3000; n1=46; n5=230
for w in(.35,.45,.5,.6,.7,.8,.9):
    h=cuenta(range(len(R)),w,D); y=[cuenta(np.where((D>=a)&(D<a+365))[0],w,D[(D>=a)&(D<a+365)]) for a in range(0,365*6-30,30)]
    B=[cuenta(rng.integers(len(R),size=n5),w) for _ in range(N)]; half=R.mean()/2; R0=R.copy(); R=R-half; Bh=[cuenta(rng.integers(len(R),size=n5),w) for _ in range(N)]; R=R0
    q1=[cuenta(rng.integers(len(R),size=n1),w)[0] for _ in range(N)]
    print(f'{w:.2f}% historia: caida {h[1]:.1f}% retirado {h[2]:.0f} en {h[3]} quemada {h[0]} total/año {R.sum()*w/6.95:.1f}% | 12m: con retiro {sum(z[2]>0 for z in y)}/{len(y)} | azar 5a: quema {100*np.mean([z[0] for z in B]):.1f}%, caida>5% {100*np.mean([z[1]>5 for z in B]):.0f}%, retiro mediano {np.median([z[2] for z in B]):.0f} | media ventaja quema {100*np.mean([z[0] for z in Bh]):.1f}%, | 1a quema {100*np.mean(q1):.1f}%')
