
import pickle,numpy as np,pandas as pd
S='/tmp/claude-0/s/006726243663/scratchpad/'; D={**pickle.load(open(S+'fam_XAUUSD_0.pkl','rb')),**pickle.load(open(S+'fam_XAUUSD_1.pkl','rb'))}; D={k:z for k,z in D.items() if len(z)>=30}
B=('pre',.79,'am','ayer',0,11); K=list(D); nd=max(z.dia.max() for z in D.values())+1
X=np.zeros((len(K),nd)); N=np.zeros((len(K),nd))
for i,k in enumerate(K): np.add.at(X[i],D[k].dia.values,D[k].R.values); np.add.at(N[i],D[k].dia.values,1)
n=N.sum(1); mu=X.sum(1)/n; sd=np.array([D[k].R.std() for k in K]); t=mu/sd*n**.5; print('variantes',len(K),'mejor t',t.max().round(2),K[t.argmax()],'| B t',t[K.index(B)].round(2))
E_=X-N*mu[:,None]; rng=np.random.default_rng(1); mx=[];tb=[]                 # sin ventaja: cada variante centrada en cero, mismos dias remuestreados
for _ in range(3000):
    w=np.bincount(rng.integers(nd,size=nd),minlength=nd); nn=N@w; q=(E_@w)/np.maximum(nn,1)/sd*np.sqrt(np.maximum(nn,1)); mx.append(q.max()); tb.append(q[K.index(B)])
mx=np.array(mx); tb=np.array(tb); print('prob. de un t como el mejor si NADA tuviera ventaja: %.0f%%; como el de B entre todas: %.0f%%; B sola: %.1f%%'%(100*(mx>=t.max()).mean(),100*(mx>=t[K.index(B)]).mean(),100*(tb>=t[K.index(B)]).mean()))
o0=[]; 
for f in pd.date_range('2024-07-01','2026-07-01',freq='6MS',tz='America/New_York'):
    g=f+pd.DateOffset(months=6); r=[]
    for k in K:
        a=D[k][D[k].t<f].R
        if len(a)>=25: r.append((a.mean()/a.std()*len(a)**.5,k))
    k=max(r)[1]; z=D[k][(D[k].t>=f)&(D[k].t<g)].R; b=D[B][(D[B].t>=f)&(D[B].t<g)].R; o0+=list(z); print(f.date(),'elige',k,'n',len(z),'R medio %.2f'%z.mean() if len(z) else '','| B n',len(b),'%.2f'%b.mean())
o0=np.array(o0); print('andando hacia adelante: n',len(o0),'R %.3f t %.2f'%(o0.mean(),o0.mean()/o0.std()*len(o0)**.5))
a=D[B].set_index(D[B].t.dt.date); m=pd.read_pickle(S+'m5B.pkl'); m=m.set_index(m.t.dt.date); a=a[a.index>=m.index[0]]; j=a.join(m,lsuffix='15',rsuffix='5',how='outer'); print('M15 vs M5 mismo periodo: n15',len(a),'R %.3f'%a.R.mean(),'n5',len(m),'R %.3f'%m.R.mean(),'dias comunes',j[['R15','R5']].dropna().shape[0],'corr %.2f'%j.R15.corr(j.R5))
