import sys; W=sys.argv[1]; src=open('/tmp/claude-0/s/006726243663/scratchpad/m2.py').read().split("if w=='sp':")[0]; sys.argv=['m2','none']; exec(src)
def st(q,mn=30):
    if len(q)<mn: return None
    r=q.R; y=(q.t.max()-q.t.min()).days/365.25; a=r[q.t<SPL]; b=r[q.t>=SPL]; mid=q.t.min()+(q.t.max()-q.t.min())/2; t=r.mean()/r.std()*len(r)**.5; u=q.R[q.t>='2022-11-01'].sum()/4.1
    ok=t>=2 and a.mean()>0 and b.mean()>0 and r[q.t<mid].mean()>0 and r[q.t>=mid].mean()>0; e=(1+.005*r).cumprod(); dd=(1-e/e.cummax().clip(lower=1)).max()
    return f"n {len(r)} ({len(r)/y:.0f}/a) R {r.mean():+.3f} t {t:+.2f} win {100*(r>0).mean():.0f} | m1 {r[q.t<mid].mean():+.2f} m2 {r[q.t>=mid].mean():+.2f} antes {a.mean():+.2f} desp {b.mean():+.2f} dd {100*dd:.1f} | PIPS/A {100*r.sum()/y:.0f} nov22+ {100*u:.0f}"+('  <<< PASA' if ok else '')
def capas(b,A,sig,sale,k,c,mx=3,trail=0,paso=0):
    """varias unidades: cada senal nueva abre otra (max mx); cada una con su stop; paso>0: solo suma si el cierre avanzo paso ATR desde la ultima."""
    O,H,L,C=(b[z].values for z in('Open','High','Low','Close')); T=b.index; s=sig.fillna(False).values; x=sale.fillna(False).values; a=A.values; o=[]; P=[]; ult=None
    for i in range(1,len(b)):
        if x[i-1] and P: o+=[(p[2],(O[i]-p[0]-p[0]*c-p[0]*.06*(T[i]-p[2]).days/365)/p[1]) for p in P]; P=[]
        elif s[i-1] and len(P)<mx and a[i-1]>0 and (not P or not paso or C[i-1]>=ult+paso*a[i-1]): e=O[i]; P.append([e,k*a[i-1],T[i],e-k*a[i-1],e]); ult=C[i-1]
        Q=[]
        for p in P:
            if L[i]<=p[3]: X=min(O[i],p[3]) if T[i]!=p[2] else p[3]; o.append((p[2],(X-p[0]-p[0]*c-p[0]*.06*(T[i]-p[2]).days/365)/p[1])); continue
            if trail: p[4]=max(p[4],C[i]); p[3]=max(p[3],p[4]-trail*a[i])
            Q.append(p)
        P=Q
    return pd.DataFrame(sorted(o),columns=['t','R'])
if W=='spd':
    b=d1('US500'); I=ind(b); c=b.Close; up=c>I['m200']; g=(I['rsi']<25)&(I['ibs']<.3)&up; ma=c>b.High.shift(); cc=.0001
    for k in(.5,.75,1,1.5,2): 
        for r,ib in((25,.3),(20,.4),(35,.35),(50,.25)): gg=(I['rsi']<r)&(I['ibs']<ib)&up; pr(f'SP dip rsi{r} ibs{ib} stop{k}',corre(b,I['atr'],gg,ma,k,cc)); 
        for m in(2,4): pr(f'  capas{m} rsi50 ibs.3 stop{k}',capas(b,I['atr'],(I['rsi']<50)&(I['ibs']<.3)&up,ma,k,cc,m))
    n=d1('NAS100').reindex(b.index); J=ind(n.dropna()); 
    v=(b.Close.pct_change()<-.01)
    for k in(1,2): pr(f'SP cae1% stop{k}',corre(b,I['atr'],v&up,ma,k,cc)); pr(f'SP cae1% sin tendencia stop{k}',corre(b,I['atr'],v,ma,k,cc))
    tm=pd.Series(b.index.day,index=b.index); fm=(tm>=25)|(tm<=2)
    for k in(1,2): pr(f'SP fin de mes stop{k}',corre(b,I['atr'],(tm>=25)&(tm<=27)&up,(tm>=3)&(tm<=10),k,cc))
if W=='spi':
    x=m15('US500'); n=m15('NAS100'); C0['US500']=.0001
    for sk in(.1,.15,.2,.25,.35):
        for m in(1.5,2): pr(f'SP zona sk{sk} x{m}',ruido(x,'US500',sk=sk,m=m))
    z=ruido(n,'NAS100',sk=.35,det=1)  # senal del Nasdaq ejecutada en SP
    xx=x[(x.index.hour*60+x.index.minute>=570)&(x.index.hour<16)]; D=dict(list(xx.groupby(xx.index.normalize()))); rg=pd.Series({d:g.High.max()-g.Low.min() for d,g in D.items()}).rolling(14).mean().shift()
    for sk in(.15,.2,.25,.35):
        o=[]
        for t in z.itertuples():
            d=t.t.normalize(); g=D.get(d)
            if g is None or pd.isna(rg.get(d)): continue
            i=g.index.searchsorted(t.t); f=g.index.searchsorted(t.ts); 
            if i>=len(g): continue
            e=g.Open.values[i]; r=sk*rg[d]; R=None
            for q in range(i,min(f,len(g))):
                if t.dr*((g.Low.values[q] if t.dr>0 else g.High.values[q])-(e-t.dr*r))<=0: R=-1; break
            if R is None: X=g.Open.values[f] if f<len(g) else g.Close.values[-1]; R=t.dr*(X-e)/r
            o.append((t.t,R-e*.0001/r))
        pr(f'SP con senal Nasdaq sk{sk}',pd.DataFrame(o,columns=['t','R']))
    # debilidad relativa: SP y Nasdaq se separan en la primera hora
    h=x.Close.resample('1h').last()
if W=='pl':
    b=d1('XAGUSD'); g=d1('XAUUSD'); b=b[b.index>='2004-01-01']; I=ind(b); c=b.Close; gc=g.Close.reindex(b.index,method='ffill'); gu=gc>gc.rolling(200).mean(); cc=C0['XAGUSD']; s10=(c>b.High.shift().rolling(10).max())&gu; no=c<0
    for k in(.75,1,1.5,2):
        for tr in(2.5,3,4): pr(f'PL rot10 stop{k} trail{tr}',corre(b,I['atr'],s10,no,k,cc,trail=tr))
        for m,pa in((3,.5),(3,1),(5,.5)): pr(f'  capas{m} paso{pa} stop{k} trail3',capas(b,I['atr'],s10,no,k,cc,m,3,pa))
    gd=~gu; s=(c<b.Low.shift().rolling(10).min())&gd
    for k in(1,2):
        for tr in(2,3): pr(f'PL corto rot10 stop{k} trail{tr}',corre(b,I['atr'],s,no,k,cc,dr=-1,trail=tr))
    gb=g.reindex(b.index,method='ffill'); gs=(gb.Close>gb.High.shift().rolling(20).max())&gu
    for k in(1,2): pr(f'PL compra por rotura del ORO20 stop{k}',corre(b,I['atr'],gs,no,k,cc,trail=3)); pr(f'PL rotura ORO20 y plata>m50 stop{k}',corre(b,I['atr'],gs&(c>I["m50"]),no,k,cc,trail=3))
    er=(c-c.shift(20)).abs()/c.diff().abs().rolling(20).sum()
    for k in(1,2): pr(f'PL rot10 eficiencia>.3 stop{k}',corre(b,I['atr'],s10&(er>.3),no,k,cc,trail=3)); pr(f'PL rot10 oro>m50 stop{k}',corre(b,I['atr'],s10&(gc>gc.rolling(50).mean())&(gc.pct_change(60)>.05),no,k,cc,trail=3))
if W=='ph4':
    x=m15('XAGUSD'); g=m15('XAUUSD')
    for tf in('1h','4h'):
        def rs(z): z=z.copy(); z.index=z.index+pd.Timedelta(hours=7); return z.resample(tf).agg(dict(Open='first',High='max',Low='min',Close='last')).dropna()
        b=rs(x); G=rs(g).reindex(b.index,method='ffill'); I=ind(b); c=b.Close; gm=G.Close; dG=d1('XAUUSD').Close; day=b.index.normalize(); f200=(dG>dG.rolling(200).mean()).shift().reindex(day,method='ffill').fillna(False).values.astype(bool); f20=(dG-dG.rolling(20).mean()).shift().reindex(day,method='ffill').values
        for n in(20,55,120):
            hh=c>b.High.shift().rolling(n).max(); ll=c<b.Low.shift().rolling(n).min(); gh=gm>G.High.shift().rolling(n).max()
            for tr in(3,5):
                pr(f'PL {tf} rot{n} trail{tr} oro200',corre(b,I['atr'],hh&f200,c<0,2,C0['XAGUSD'],trail=tr)); pr(f'PL {tf} rot{n} trail{tr} oro20 y oro rompe',corre(b,I['atr'],hh&(f20>0)&gh,c<0,2,C0['XAGUSD'],trail=tr)); pr(f'PL {tf} corto rot{n} trail{tr} oro20',corre(b,I['atr'],ll&(f20<0),c<0,2,C0['XAGUSD'],dr=-1,trail=tr))
        for th in(5,10): pr(f'PL {tf} dip rsi{th} oro200',corre(b,I['atr'],(I['rsi']<th)&f200&(f20>0),c>I['m5'],3,C0['XAGUSD']))
