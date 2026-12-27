import sys; w=sys.argv[1]; sys.path.insert(0,'/tmp/claude-0/s/006726243663/scratchpad'); sys.argv=['x','x']
from n2 import *; import itertools,pickle
def d1(s):
    if s=='US500': x=pd.read_csv('data/mt5/US500_H4.csv.gz',sep='\t')
    elif s=='NAS100': x=pd.read_csv('data/mt5/USTEC_H4.csv.gz',sep='\t')
    elif s=='XAUUSD': x=pd.read_csv('data/mt5/XAUUSD_H4.csv.gz',sep='\t')
    else:
        from fibfvg.longhold import load_long
        a=load_long('XAGUSD'); a.index=a.index.tz_localize(None); a=a[['Open','High','Low','Close']]
        b=pd.read_csv('data/ic/XAGUSD_M15.csv',index_col=0,parse_dates=True); b.index=b.index.tz_convert('America/New_York').tz_localize(None)+pd.Timedelta(hours=7)
        b=b.resample('1D').agg(dict(Open='first',High='max',Low='min',Close='last')).dropna(); b=b[b.index.dayofweek<5]; a=a[a.index<b.index[0]]; return pd.concat([a,b])
    x.index=pd.to_datetime(x['<DATE>']+' '+x['<TIME>'],format='%Y.%m.%d %H:%M:%S'); x.columns=[c.strip('<>').title() for c in x.columns]
    x=x[['Open','High','Low','Close']].resample('1D').agg(dict(Open='first',High='max',Low='min',Close='last')).dropna(); return x[x.index.dayofweek<5]
def ind(b):
    c=b.Close; d=c.diff(); u=d.clip(lower=0).ewm(alpha=.5,adjust=False).mean(); v=(-d.clip(upper=0)).ewm(alpha=.5,adjust=False).mean()
    tr=pd.concat([b.High-b.Low,(b.High-c.shift()).abs(),(b.Low-c.shift()).abs()],axis=1).max(axis=1)
    return dict(rsi=100-100/(1+u/v.replace(0,1e-9)),ibs=(c-b.Low)/(b.High-b.Low).replace(0,np.nan),atr=tr.ewm(alpha=.05,adjust=False).mean(),m5=c.rolling(5).mean(),m200=c.rolling(200).mean(),m50=c.rolling(50).mean())
def corre(b,A,sig,sale,k,c,dr=1,maxd=999,trail=0):
    """sig/sale: bool en el cierre del dia; entra/sale en la apertura siguiente."""
    O,H,L,C=(b[z].values for z in('Open','High','Low','Close')); T=b.index; s=sig.fillna(False).values; x=sale.fillna(False).values; a=A.values; o=[]; q=0; n=len(b)
    while q<n-1:
        if not s[q] or not a[q]>0: q+=1; continue
        e=O[q+1]; r=k*a[q]; sl=e-dr*r; X=None; best=e
        for j in range(q+1,n):
            if dr*(O[j]-sl)<=0 and j>q+1: X=O[j]; break
            if dr*((L[j] if dr>0 else H[j])-sl)<=0: X=sl; break
            if (x[j] or j-q>=maxd) and j<n-1: X=O[j+1]; break
            if trail: best=max(best*dr,C[j]*dr)*dr; sl=max(sl*dr,(best-dr*trail*a[j])*dr)*dr
        if X is None: break
        ng=(T[j]-T[q+1]).days; o.append((T[q+1],(dr*(X-e)-e*c-e*.06*ng/365)/r)); q=j if j>q else q+1
    return pd.DataFrame(o,columns=['t','R'])
if w=='sp':
    for s in('US500','NAS100'):
        b=d1(s); b=b[b.index>='2012-08-06']; I=ind(b); c=b.Close; up=c>I['m200']; tres=(c<c.shift())&(c.shift()<c.shift(2))&(c.shift(2)<c.shift(3)); nl=b.Low<b.Low.shift().rolling(5).min()
        S_={'rsi15':I['rsi']<15,'rsi25':I['rsi']<25,'ibs.2':I['ibs']<.2,'3baj':tres,'low5':c<=c.rolling(5).min(),'rsi15|ibs.2':(I['rsi']<15)|(I['ibs']<.2),'rsi15|ibs.2|3b':(I['rsi']<15)|(I['ibs']<.2)|tres,'rsi25&ibs.3':(I['rsi']<25)&(I['ibs']<.3),'rsi25|ibs.2':(I['rsi']<25)|(I['ibs']<.2)}
        X_={'m5':c>I['m5'],'maxayer':c>b.High.shift(),'rsi65':I['rsi']>65}
        for (n,g),(m,z),k in itertools.product(S_.items(),X_.items(),(2,3)): pr(f'{s} D {n} sale {m} stop{k}',corre(b,I['atr'],g&up,z,k,C0[s]))
if w=='plata':
    b=d1('XAGUSD'); b=b[b.index>='2005-01-01']; I=ind(b); c=b.Close; g=d1('XAUUSD'); gc=g.Close.reindex(b.index,method='ffill'); gu=gc>gc.rolling(200).mean(); g50=gc>gc.rolling(50).mean(); cc=C0['XAGUSD']; print(b.index[0],len(b))
    up=c>I['m200']; dn=c<I['m200']; rat=gc/c; zr=(rat-rat.rolling(100).mean())/rat.rolling(100).std()
    for n,k in((20,2),(55,2),(100,3)):
        hh=c>b.High.shift().rolling(n).max(); ll=c<b.Low.shift().rolling(n).min()
        for f,ff in(('todo',up|dn),('oro200',gu),('oro200+plata200',gu&up)):
            for tr in(2,3,4): pr(f'PLATA rot{n} {f} trail{tr}',corre(b,I['atr'],hh&ff,c<0,k,cc,trail=tr))
        pr(f'PLATA corto rot{n} trail3',corre(b,I['atr'],ll&dn&~gu,c<0,k,cc,dr=-1,trail=3))
    for th in(10,15,25):
        for f,ff in(('plata200',up),('oro200',gu),('ambos',gu&up),('oro50',g50&gu)):
            pr(f'PLATA dip rsi{th} {f}',corre(b,I['atr'],(I['rsi']<th)&ff,c>I['m5'],3,cc)); 
        pr(f'PLATA rebote corto rsi{100-th}',corre(b,I['atr'],(I['rsi']>100-th)&dn,c<I['m5'],3,cc,dr=-1))
    for z in(1,1.5,2):
        pr(f'PLATA ratio z>{z} oro alcista',corre(b,I['atr'],(zr>z)&gu,zr<0,3,cc)); pr(f'PLATA ratio z<-{z} corto',corre(b,I['atr'],(zr<-z)&~gu,zr>0,3,cc,dr=-1))
    for n in(5,10,20,60):
        mo=gc.pct_change(n); ms=c.pct_change(n); pr(f'PLATA oro sube {n}d plata rezagada',corre(b,I['atr'],(mo>0)&(ms<mo)&gu,(ms>mo)|(mo<0),3,cc,maxd=n)); pr(f'PLATA mom{n} oro+plata',corre(b,I['atr'],(mo>0)&(ms>0)&gu&up,(mo<0),3,cc))
if w=='amd':
    from fibfvg.real_2500 import amd_trades
    g=pd.DataFrame(amd_trades('XAUUSD')); print(g.columns.tolist(),len(g)); print(g.head(2).to_string())
    x=m15('XAGUSD'); H,L,C,O=(x[z].values for z in('High','Low','Close','Open')); tt=pd.to_datetime(g.t,utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None); dc='dr' if 'dr' in g else ('d' if 'd' in g else 'dir')
    if dc in g:
        for sk in(4,8,16):
            for tg in(1,2,None):
                o=[]
                for t,d in zip(tt,g[dc]):
                    d=1 if d in(1,'long','buy') else -1; i=x.index.searchsorted(t); 
                    if i<16 or i>=len(x)-2: continue
                    e=O[i] if x.index[i]>=t else O[i+1]; sl=L[i-sk:i].min() if d>0 else H[i-sk:i].max(); r=d*(e-sl)
                    if r<.0025*e: r=.0025*e; sl=e-d*r
                    R=None
                    for q in range(i,min(i+26,len(x))):
                        if x.index[q].date()!=x.index[i].date() or x.index[q].hour>=16: break
                        if d*((L[q] if d>0 else H[q])-sl)<=0: R=-1; break
                        if tg and d*((H[q] if d>0 else L[q])-e)>=tg*r: R=tg; break
                    if R is None: R=d*(C[q]-e)/r
                    o.append((t,R-e*C0['XAGUSD']/r))
                pr(f'PLATA senal del oro stop{sk} tg{tg}',pd.DataFrame(o,columns=['t','R']))
if w=='nq':
    x=m15('NAS100'); y=m15('US500'); b=ruido(x,'NAS100',sk=.35); pr('BASE',b)
    d=d1('NAS100'); I=ind(d); dy=b.t.dt.normalize(); prev=lambda s: s.shift().reindex(dy,method='ffill').values
    sp=y.Close.reindex(b.t-pd.Timedelta(minutes=15),method='ffill').values; oy=y[(y.index.hour==9)&(y.index.minute==30)].Open; oy.index=oy.index.normalize(); so=oy.reindex(dy).values; b['conf']=np.sign(sp-so)==b.dr
    b['h']=b.t.dt.hour+b.t.dt.minute/60; b['vol']=prev(I['atr']/d.Close); med=(I['atr']/d.Close).rolling(250).median(); b['volalta']=b.vol.values>prev(med); b['t200']=np.sign(prev(d.Close-I['m200']))==b.dr; b['n']=b.groupby(dy).cumcount(); b['dow']=b.t.dt.dayofweek; b['nr']=prev((d.High-d.Low)<(d.High-d.Low).rolling(5).mean())
    for k,q in(('SP500 confirma',b.conf),('SP no confirma',~b.conf),('vol alta',b.volalta),('vol baja',~b.volalta),('a favor 200',b.t200),('contra 200',~b.t200),('1a del dia',b.n==0),('2a+',b.n>0),('antes 12h',b.h<12),('12-14h',(b.h>=12)&(b.h<14)),('desde 14h',b.h>=14),('ayer estrecho',b.nr.astype(bool)),('ayer ancho',~b.nr.astype(bool))): pr('  '+k,b[q])
    for sk in(.15,.2,.25,.3):
        for m in(1.25,1.5): pr(f'stop{sk} x{m}',ruido(x,'NAS100',sk=sk,m=m))
    for sk in(.2,.25): pr(f'stop{sk} coste x2',ruido(x,'NAS100',sk=sk,cx=2))
