import pickle,pandas as pd,numpy as np; S='/tmp/claude-0/s/006726243663/scratchpad/'; rng=np.random.default_rng(1)
p=pickle.load(open(S+'oro_mt5.pkl','rb')).copy(); p['t']=pd.to_datetime(p.t); c4,st=pickle.load(open(S+'st4.pkl','rb'))
h=pd.read_csv('data/mt5/XAUUSD_H4.csv.gz',sep='\t'); h.index=pd.to_datetime(h['<DATE>']+' '+h['<TIME>']); D=h['<CLOSE>'].resample('1D').last().dropna(); sg=np.sign(D-D.rolling(20).mean()).shift()
p['lado']=sg.reindex(p.t.dt.normalize()).values; p['favor']=[st[c4.searchsorted(t,side='right')-1]==l for t,l in zip(p.t,p.lado)]
# control del lado deducido contra el calculado en las fechas comunes
def f(n,z):
    a,b=z[z.favor].R,z[~z.favor].R; r=z.R.values; k=len(a); q=np.mean([r[rng.permutation(len(r))[:k]].mean()>=a.mean() for _ in range(5000)]); print(f'{n}: todas {len(z)} {100*r.mean():+.1f} | a favor {k} {100*a.mean():+.1f} t {a.mean()/a.std()*k**.5:.2f} | en contra {len(b)} {100*b.mean():+.1f} | p {q:.2f}')
f('ORO MT5 2020-ago2022 (no usado)',p[p.t<'2022-09-01']); f('ORO MT5 sep2022-2026',p[p.t>='2022-09-01']); f('ORO MT5 todo',p)
