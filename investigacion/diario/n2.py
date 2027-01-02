import sys; sys.path.insert(0,'/tmp/claude-0/s/006726243663/scratchpad'); a_=sys.argv; sys.argv=['x','XAUUSD','none']
src=open('/tmp/claude-0/s/006726243663/scratchpad/n1.py').read().rsplit('dict(i=',1)[0]; exec(src); sys.argv=a_
def ruido(x,s,ini=570,fin=960,m=1.5,ff='tend20',paso=1,sk=.35,cx=1,ma=20,ndias=14,minb=20,week=True,ret=False,salida='ambos',det=False):
    mi=x.index.hour*60+x.index.minute; x=x[(mi>=ini)&(mi<fin)]; c=C0[s]*cx; D=[(d,g) for d,g in x.groupby(x.index.normalize()) if len(g)>=minb and (d.dayofweek<5 or not week)]
    dc=pd.Series({d:g.Close.iloc[-1] for d,g in D}); rng=pd.Series({d:g.High.max()-g.Low.min() for d,g in D}).rolling(14).mean().shift(); sma=dc.rolling(ma).mean().shift(); pc=dc.shift()
    P=pd.DataFrame({d:pd.Series(np.abs(g.Close.values/g.Open.values[0]-1),index=(g.index-d)) for d,g in D}).T; sg=P.rolling(ndias).mean().shift(); o=[]
    for d,g in D:
        if pd.isna(pc[d]) or pd.isna(rng[d]) or pd.isna(sma[d]): continue
        O,H,L,C=(g[z].values for z in('Open','High','Low','Close')); v=sg.loc[d].reindex(g.index-d).values*m; up=max(O[0],pc[d])*(1+v); dn=min(O[0],pc[d])*(1-v); vw=np.cumsum((H+L+C)/3)/np.arange(1,len(g)+1); pos=None; rk=sk*rng[d]; N=len(g)
        for q in range(1,N-1):
            if pos:
                dr,e,t0,sl=pos
                if dr*(L[q] if dr>0 else H[q])<=dr*sl: o.append((t0,(-rk-e*c)/rk,rk,dr,g.index[q],e,sl)); pos=None; continue
            if (q+1)%paso: continue
            if pos and ((dr>0 and C[q]<max(up[q],vw[q])) or (dr<0 and C[q]>min(dn[q],vw[q]))): o.append((t0,(dr*(O[q+1]-e)-e*c)/rk,rk,dr,g.index[q+1],e,sl)); pos=None
            if not pos and q<N-3:
                dr=1 if C[q]>up[q] else -1 if C[q]<dn[q] else 0
                if dr and not(ff=='largo' and dr<0) and not(ff=='tend20' and dr*(pc[d]-sma[d])<=0): e=O[q+1]; pos=(dr,e,g.index[q+1],e-dr*rk)
        if pos: dr,e,t0,sl=pos; hit=dr*(L[-1] if dr>0 else H[-1])<=dr*sl; o.append((t0,((-rk if hit else dr*(C[-1]-e))-e*c)/rk,rk,dr,g.index[-1]+pd.Timedelta(minutes=14),e,sl))
    return pd.DataFrame(o,columns=['t','R','rk','dr','ts','e','sl'])
if __name__=='__main__':
    w=sys.argv[1]
    if w=='rob':
        x=m15('NAS100'); b=ruido(x,'NAS100'); pr('BASE',b); print(b.groupby(b.t.dt.year).R.agg(['size','sum']).round(1).T.to_string()); pr('largos',b[b.dr>0]); pr('cortos',b[b.dr<0])
        k=int(.05*len(b)); print('sin 5% mejor',np.sort(b.R)[:-k].mean().round(3),'stop med pips',(b.rk/.1).median())
        for kw in(dict(cx=2),dict(cx=3),dict(sk=.25),dict(sk=.5),dict(sk=.7),dict(m=1.25),dict(m=1.75),dict(m=2),dict(ma=10),dict(ma=50),dict(ma=100),dict(ndias=7),dict(ndias=30)): pr(str(kw),ruido(x,'NAS100',**kw))
        h=mt5_h1('USTEC_H1.csv.gz'); h=h[h.index>='2016-02-01']; h.index=h.index.tz_convert('America/New_York').tz_localize(None); h=h[~h.index.duplicated()]
        for i in(540,600):
            for m in(1,1.5):
                q=ruido(h,'NAS100',ini=i,m=m,minb=5); pr(f'H1 desde {i//60}h x{m} TODO',q); pr('   2016-ago2022 (no usado)',q[q.t<'2022-09-01'])
    if w=='otros':
        for s,ses in(('US500',((570,960),)),('XAUUSD',((180,960),(480,960),(570,960))),('BTCUSD',((570,960),(480,960),(180,960)))):
            x=m15(s)
            if s=='BTCUSD': x=x[x.index>='2018-01-01']
            for a,f in ses:
                for m in(1,1.5):
                    for ff in('todo','tend20'): pr(f'{s} {a//60}h-{f//60}h x{m} {ff}',ruido(x,s,a,f,m,ff))
    if w=='plata':
        s='XAGUSD'; x=m15(s)
        for a,f in((180,960),(480,960),(180,720)):
            for m in(1,1.5,2):
                for ff in('tend20','largo'): pr(f'{s} {a//60}h-{f//60}h x{m} {ff}',ruido(x,s,a,f,m,ff))
