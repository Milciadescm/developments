import pickle,numpy as np,pandas as pd; rng=np.random.default_rng(9)
o=pd.DataFrame([x[:3] for x in pickle.load(open('/tmp/claude-0/s/006726243663/scratchpad/ops4.pkl','rb'))],columns=['t','k','R']); t=pd.to_datetime(o.t,utc=True).dt.tz_convert('America/New_York'); root=lambda f:t.dt.strftime(f).map(lambda q:sum(map(int,q))%3==0).values
for k in('ORO','BTC','USTEC'):
    m=(o.k==k).values; r=o.R.values[m]; print(k,'todas',len(r),'%+.1f'%(100*r.mean()))
    for n,f in(('fecha','%d%m%Y'),('hora','%H%M')):
        z=root(f)[m]
        if z.sum()<10 or (~z).sum()<10: print('  ',n,'sin variedad de horas',z.sum()); continue
        p=np.mean([r[rng.permutation(len(r))[:z.sum()]].mean()>=r[z].mean() for _ in range(5000)]); print(f'   {n} 3-6-9: n {z.sum()} {100*r[z].mean():+.1f} pips | resto n {(~z).sum()} {100*r[~z].mean():+.1f} | p {p:.2f}')
