import sys; W0=sys.argv[1]; src=open('/tmp/claude-0/s/006726243663/scratchpad/m5.py').read().split("if W=='spd':")[0]; sys.argv=['m5','none']; exec(src); W=W0
def an(n,p,desde='2005'):
    p=p.sort_values('t'); print(n,st(p)); print('   ',(100*p.R.groupby(p.t.dt.year).sum()).round().astype(int).to_dict()); k=np.sort(p.R)[::-1]; print('    sin 3 mejores %.3f sin 5 %.3f'%(k[3:].mean(),k[5:].mean()),flush=True)
if W=='sp':
    x=m15('US500'); n=m15('NAS100'); xx=x[(x.index.hour*60+x.index.minute>=570)&(x.index.hour<16)]; D=dict(list(xx.groupby(xx.index.normalize()))); rg=pd.Series({d:g.High.max()-g.Low.min() for d,g in D.items()}).rolling(14).mean().shift()
    def cruz(z,sk,c,lag=0,inv=1):
        o=[]
        for t in z.itertuples():
            d=t.t.normalize(); g=D.get(d)
            if g is None or pd.isna(rg.get(d)): continue
            i=g.index.searchsorted(t.t)+lag; f=g.index.searchsorted(t.ts); dr=t.dr*inv
            if i>=len(g) or f<=i: continue
            e=g.Open.values[i]; r=sk*rg[d]; R=None
            for q in range(i,min(f,len(g))):
                if dr*((g.Low.values[q] if dr>0 else g.High.values[q])-(e-dr*r))<=0: R=-1; break
            if R is None: X=g.Open.values[f] if f<len(g) else g.Close.values[-1]; R=dr*(X-e)/r
            o.append((t.t,R-e*c/r))
        return pd.DataFrame(o,columns=['t','R'])
    for sn in(.25,.35):
        z=ruido(n,'NAS100',sk=sn,det=1)
        for sk in(.2,.25,.3): an(f'SP senal NQ(stop {sn}) sk{sk} coste .00015',cruz(z,sk,.00015))
    z=ruido(n,'NAS100',sk=.35,det=1); an('coste .0003',cruz(z,.25,.0003)); an('entra 15 min tarde',cruz(z,.25,.00015,1)); an('direccion contraria',cruz(z,.25,.00015,0,-1))
    q=ruido(n,'NAS100',sk=.25,det=1); a=cruz(z,.25,.00015); m=a.assign(d=a.t.dt.normalize()).merge(q.assign(d=q.t.dt.normalize()),on='d'); print('corr con USTEC %.2f'%m.R_x.corr(m.R_y),len(m))
if W=='pl':
    b=d1('XAGUSD'); g=d1('XAUUSD'); b=b[b.index>='2004-01-01']; I=ind(b); c=b.Close; gc=g.Close.reindex(b.index,method='ffill'); gu=gc>gc.rolling(200).mean(); s=(c>b.High.shift().rolling(10).max())&gu; no=c<0
    for m,pa,k,tr,co in((3,.5,2,3,1),(3,1,2,3,1),(4,.5,2,3,1),(5,.5,2,3,1),(5,.5,2,2.5,1),(3,.5,2,2.5,1),(3,.5,2,3,3)):
        p=capas(b,I['atr'],s,no,k,C0['XAGUSD']*co,m,tr,pa); an(f'PL capas{m} paso{pa} trail{tr} coste x{co}',p); print('    2013-24: %.0f pips/a'%(100*p.R[(p.t>='2013')&(p.t<'2025')].sum()/12))
