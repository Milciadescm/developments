import sys; src=open('/tmp/claude-0/s/006726243663/scratchpad/m2.py').read().split("if w=='sp':")[0]; sys.argv=['m2','none']; exec(src)
import pickle; P='/tmp/claude-0/s/006726243663/scratchpad/'; rng=np.random.default_rng(5); ops=[o for o in pickle.load(open(P+'ops4.pkl','rb')) if o[1] in('ORO','BTC','USTEC')]
q=open('fibfvg/real_2500.py').read().replace('bot="CC-AMD"','bot="CC-AMD", lado=lado'); 
import types,fibfvg; m=types.ModuleType('fibfvg.r25'); m.__file__='fibfvg/real_2500.py'; m.__package__='fibfvg'; exec(compile(q,'r25','exec'),m.__dict__)
lad={pd.Timestamp(v['t']).tz_convert('America/New_York').date():v['lado'] for v in m.amd_trades('XAUUSD')}; ses={v.t:v.dr for v in ruido(m15('NAS100'),'NAS100',sk=.25).itertuples()}
R=[]
for sym,k in(('XAUUSD','ORO'),('NAS100','USTEC'),('BTCUSD','BTC'),('US500','SP')):
    x=m15(sym); x=x[x.index>='2018-01-01']; y=x.copy(); y.index=y.index+pd.Timedelta(hours=7); h=y.resample('4h').agg(dict(Open='first',High='max',Low='min',Close='last')).dropna(); O,C=h.Open.values,h.Close.values; st=np.zeros(len(h)); cur=0; up=dn=None
    for i in range(1,len(h)):
        if C[i]>O[i]:
            if C[i-1]<=O[i-1]: up=O[i]
            if dn is not None and C[i]>dn: cur=1
        elif C[i]<O[i]:
            if C[i-1]>=O[i-1]: dn=O[i]
            if up is not None and C[i]<up: cur=-1
        st[i]=cur
    cierre=h.index+pd.Timedelta(hours=4)
    D=y.resample('1D').agg(dict(High='max',Low='min')).dropna(); Wk=y.resample('W-FRI').agg(dict(High='max',Low='min')).dropna()
    if k=='SP':
        sp=open(P+'m7.py').read(); i=sp.index('def cruz2'); j=sp.index('def tc'); exec(sp[i:j]); L=[(v.t,v.dr,v.R) for v in cruz2(m15('NAS100'),x).itertuples()]
    else:
        L=[]
        for o in ops:
            if o[1]!=k: continue
            t=o[0].tz_convert('America/New_York').tz_localize(None); d=-1 if k=='BTC' else ses.get(t) if k=='USTEC' else lad.get(t.date())
            if d: L.append((t,d,o[2]))
    for t,d,r in L:
        z=t+pd.Timedelta(hours=7); i=cierre.searchsorted(z,side='right')-1; a=D.index.searchsorted(z.normalize())-1; w=Wk.index.searchsorted(z.normalize())-1; e=x.Open.get(t,np.nan)
        def pos(F,j): return (e-F.Low.values[j])/(F.High.values[j]-F.Low.values[j])
        pd_,pw=pos(D,a),pos(Wk,w); f=lambda p:(p>=.62 if d<0 else p<=.38); R.append((k,t,r,st[i]==d,f(pd_),f(pw)))
Z=pd.DataFrame(R,columns=['k','t','R','4H a favor','OTE dia','OTE semana'])
for k,g in Z.groupby('k'):
    print(k,'todas',len(g),'%+.1f'%(100*g.R.mean()))
    for c in g.columns[3:]:
        u=g[c].values.astype(bool); r=g.R.values
        if u.sum()<8: print('  ',c,'solo',u.sum()); continue
        p=np.mean([r[rng.permutation(len(r))[:u.sum()]].mean()>=r[u].mean() for _ in range(4000)]); print(f'   {c}: n {u.sum()} {100*r[u].mean():+.1f} | resto n {(~u).sum()} {100*r[~u].mean() if (~u).any() else 0:+.1f} | p {p:.2f} | suma con filtro {100*r[u].sum():+.0f} de {100*r.sum():+.0f}')
