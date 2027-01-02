import sys; WX=sys.argv[1]; src=open('/tmp/claude-0/s/006726243663/scratchpad/m6.py').read().split("if W=='sp':")[0]; sys.argv=['m6','none']; exec(src); W=WX
def cruz2(n,x,sk=.25,m=1.5,c=.00015,ma=20,ndias=14,ambos=0,lag=0,paso=1):
    """senal, zona y salida del Nasdaq; entrada, stop y resultado en US500. El stop es solo el de US500. Sin mirar el futuro."""
    f=lambda z:z[(z.index.hour*60+z.index.minute>=570)&(z.index.hour<16)]; ix=f(n).index.intersection(f(x).index); n=n.loc[ix]; x=x.loc[ix]; D=[(d,g) for d,g in n.groupby(n.index.normalize()) if len(g)>=20 and d.dayofweek<5]; X=dict(list(x.groupby(x.index.normalize())))
    dc=pd.Series({d:g.Close.iloc[-1] for d,g in D}); sma=dc.rolling(ma).mean().shift(); pc=dc.shift(); rg=pd.Series({d:X[d].High.max()-X[d].Low.min() for d,_ in D}).rolling(14).mean().shift(); xc=pd.Series({d:X[d].Close.iloc[-1] for d,_ in D}); xs=xc.rolling(20).mean().shift(); xp=xc.shift()
    sg=pd.DataFrame({d:pd.Series(np.abs(g.Close.values/g.Open.values[0]-1),index=g.index-d) for d,g in D}).T.rolling(ndias).mean().shift(); o=[]
    for d,g in D:
        if pd.isna(pc[d]) or pd.isna(rg[d]) or pd.isna(sma[d]): continue
        O,H,L,C=(g[z].values for z in('Open','High','Low','Close')); o2,h2,l2,c2=(X[d][z].values for z in('Open','High','Low','Close')); v=sg.loc[d].reindex(g.index-d).values*m; up=max(O[0],pc[d])*(1+v); dn=min(O[0],pc[d])*(1-v); vw=np.cumsum((H+L+C)/3)/np.arange(1,len(g)+1); pos=None; rk=sk*rg[d]; N=len(g)
        for q in range(1,N-1):
            if pos:
                dr,e,t0=pos
                if dr*((l2[q] if dr>0 else h2[q])-e)<=-rk: o.append((t0,-1-e*c/rk,rk,dr)); pos=None; continue
                if (dr>0 and C[q]<max(up[q],vw[q])) or (dr<0 and C[q]>min(dn[q],vw[q])): o.append((t0,(dr*(o2[q+1]-e)-e*c)/rk,rk,dr)); pos=None
            if not pos and q<N-3-lag:
                dr=1 if C[q]>up[q] else -1 if C[q]<dn[q] else 0
                if dr and dr*(pc[d]-sma[d])>0 and not(ambos and dr*(xp[d]-xs[d])<=0): e=o2[q+1]; pos=(dr,e,g.index[q+1])
        if pos: dr,e,t0=pos; o.append((t0,((-rk if dr*((l2[-1] if dr>0 else h2[-1])-e)<=-rk else dr*(c2[-1]-e))-e*c)/rk,rk,dr))
    return pd.DataFrame(o,columns=['t','R','rk','dr'])
def tc(p,g): z=p.assign(g=g).groupby('g').R.sum(); return z.mean()/z.std()*len(z)**.5
if W=='sp':
    x=m15('US500'); n=m15('NAS100')
    an('NQ->NQ control (debe parecerse a ruido)',cruz2(n,n,.25,c=.00012)); an('ruido',ruido(n,'NAS100',sk=.25))
    for sk in(.15,.2,.25,.3,.35,.5): an(f'NQ->SP sk{sk}',cruz2(n,x,sk))
    for kw in(dict(m=1.25),dict(m=1.75),dict(m=2),dict(ma=10),dict(ma=50),dict(ndias=20),dict(ambos=1),dict(c=.0003)): an('NQ->SP sk.25 '+str(kw),cruz2(n,x,**kw))
    p=cruz2(n,x); print('t por dia %.2f'%tc(p,p.t.dt.normalize())); an('largos',p[p.dr>0]); an('cortos',p[p.dr<0])
    q=ruido(n,'NAS100',sk=.25); A=p.groupby(p.t.dt.normalize()).R.sum(); B=q.groupby(q.t.dt.normalize()).R.sum(); print('corr diaria con USTEC %.2f'%A.align(B,fill_value=0)[0].corr(A.align(B,fill_value=0)[1]),'stop medio pips',(p.rk/.1).median())
if W=='pl':
    b=d1('XAGUSD'); g=d1('XAUUSD'); b=b[b.index>='2004-01-01']; I=ind(b); c=b.Close; gc=g.Close.reindex(b.index,method='ffill'); gu=gc>gc.rolling(200).mean(); s=(c>b.High.shift().rolling(10).max())&gu
    for m,tr in((3,2.5),(3,3),(5,2.5)): p=capas(b,I['atr'],s,c<0,2,C0['XAGUSD'],m,tr,.5); G=(p.t.diff().dt.days>40).cumsum(); print(m,tr,'t agrupado por tendencia %.2f'%tc(p,G),'grupos',G.nunique(),'| t mensual %.2f'%tc(p,p.t.dt.to_period('M')))
    for nn in(8,10,15,20,40): an(f'rot{nn} capas3 trail2.5',capas(b,I['atr'],(c>b.High.shift().rolling(nn).max())&gu,c<0,2,C0['XAGUSD'],3,2.5,.5))
    rn=np.random.default_rng(1); base=[]
    for _ in range(60): z=pd.Series(rn.random(len(b))<s[gu].mean(),index=b.index)&gu; base.append(capas(b,I['atr'],z,c<0,2,C0['XAGUSD'],3,2.5,.5).R.sum())
    r0=capas(b,I['atr'],s,c<0,2,C0['XAGUSD'],3,2.5,.5).R.sum(); print('azar con mismo filtro: media %.0f R, real %.0f R, p=%.3f'%(np.mean(base),r0,(np.array(base)>=r0).mean()))
