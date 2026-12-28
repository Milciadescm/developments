"""OB de 4 horas (CISD) -> vuelta a la zona -> CISD en M15 -> objetivo en la liquidez. Reglas fijadas antes de ver resultados.
Zona: racha de velas 4H a favor cuya apertura se pierde con un cierre (CISD); zona = apertura de la racha .. extremo. Entrada: apertura M15 siguiente
al CISD de M15; stop = extremo desde el toque; una entrada por zona; una posicion a la vez."""
import sys; s=sys.argv[1]; src=open('/tmp/claude-0/s/006726243663/scratchpad/m2.py').read().split("if w=='sp':")[0]; sys.argv=['m2','none']; exec(src)
import pickle
x=m15(s); x=x[x.index>='2018-01-01']; x.index=x.index+pd.Timedelta(hours=7); T=x.index; n=len(x); M={1:[x[k].values for k in('Open','High','Low','Close')],-1:[-x[k].values for k in('Open','Low','High','Close')]}
h4=x.resample('4h').agg(dict(Open='first',High='max',Low='min',Close='last')).dropna(); fin4=T.searchsorted(h4.index+pd.Timedelta(hours=4))   # primera M15 tras cerrar la vela 4H
W={1:[h4[k].values for k in('Open','High','Low','Close')],-1:[-h4[k].values for k in('Open','Low','High','Close')]}
dd=x.resample('1D').agg(dict(High='max',Low='min',Close='last')).dropna(); sm=np.sign(dd.Close-dd.Close.rolling(20).mean()).shift().reindex(T.normalize()).values; vie=(T.dayofweek==4)&(T.hour>=22)
def senales():
    """marco espejo: dr=1 = venta en el espejo. Se trabaja siempre como VENTA sobre M[g]; g=1 venta real, g=-1 compra real."""
    o=[]
    for g in(1,-1):
        O4,H4,L4,C4=W[g]; O,H,L,C=M[g]; k=0; ini=None
        for i in range(1,len(h4)-1):
            if C4[i]>O4[i]:
                if ini is None or C4[i-1]<=O4[i-1]: ini=i
                continue
            if ini is None or C4[i]>=O4[ini]: continue
            hi=H4[ini:i+1].max(); lo=O4[ini]; a=ini; ini=None            # CISD de 4H: cierre bajo la apertura de la racha
            q0=fin4[i]; q1=min(q0+960,n-2); hh=H[q0:q1]; w=np.flatnonzero(hh>=lo)
            if len(w)==0: continue
            t=q0+w[0]; low=L[q0:t].min() if t>q0 else L4[a:i+1].min(); low=min(low,L4[i])
            if hi<=low: continue
            ex=H[t]; r=None
            for q in range(t,min(t+96,n-2)):
                ex=max(ex,H[q])
                if C[q]>hi: break
                if C[q]<O[q] and q>t-1:                                     # CISD M15: cierre bajo la apertura de la ultima racha alcista
                    z=q-1
                    while z>q0 and C[z]<=O[z]: z-=1
                    while z>q0 and C[z-1]>O[z-1]: z-=1
                    if C[q]<O[z] and H[z:q+1].max()>=lo: r=q+1; break
            if r is None: continue
            o.append(dict(q=r,g=g,ex=ex,low=low,prof=(ex-low)/(hi-low),tend=-g*sm[r]))
    return sorted(o,key=lambda v:v['q'])
SG=senales()
def corre_(SG,obj='liq',vel=480,noche=True,ote=False,tend=False,ses=False,rmin=2,be=False,c=C0[s]):
    out=[]; libre=0
    for v in SG:
        q,g=v['q'],v['g']
        if q<libre or (ote and not .62<=v['prof']<=.90) or (tend and v['tend']<=0) or (ses and not 14<=T[q].hour<22): continue
        O,H,L,C=M[g]; e=O[q]; k=v['ex']-e
        if k<=3*abs(e)*c: continue
        tp=v['low'] if obj=='liq' else e-obj*k
        if (e-tp)/k<rmin-1e-9: continue
        sl=v['ex']; R=None; f=min(q+vel,n-1)
        for j in range(q,f):
            if H[j]>=sl: R=(e-max(sl,O[j] if j>q else sl))/k; break
            if L[j]<=tp: R=(e-tp)/k; break
            if be and e-L[j]>=k: sl=min(sl,e)
            if not noche and vie[j]: R=(e-C[j])/k; break
        else: j=f; R=(e-O[f])/k
        dias=(T[j]-T[q]).total_seconds()/86400; out.append((T[q],R-abs(e)*(c+.06*max(0,round(dias))/365)/k,k,-g,T[j],(e-tp)/k)); libre=j+1
    return pd.DataFrame(out,columns=['t','R','rk','dr','ts','rr'])
VAR={}
for hold,(vel,no) in dict(REAL_5dias=(480,True),GFT_24h=(92,False)).items():
    for nom,kw in {'liquidez':{}, 'liq+OTE':dict(ote=1),'liq+tend':dict(tend=1),'liq+OTE+tend':dict(ote=1,tend=1),'liq+NY':dict(ses=1),'liq+empate a 1R':dict(be=1),'2R':dict(obj=2),'2R+OTE':dict(obj=2,ote=1),'2R+tend':dict(obj=2,tend=1),'2R+OTE+tend':dict(obj=2,ote=1,tend=1),'3R+tend':dict(obj=3,tend=1),'1R':dict(obj=1,rmin=1)}.items(): VAR[hold,nom]=corre_(SG,vel=vel,noche=no,**kw)
# control: mismas entradas movidas al azar (mismo lado, hora y tamano de stop)
rng=np.random.default_rng(4); ctl=[]
for _ in range(12):
    Q=[]
    for v in SG:
        q=v['q']+int(rng.integers(-20,21))*96
        if not 200<q<n-600: continue
        e0=M[v['g']][0][v['q']]; e=M[v['g']][0][q]; f=abs(e/e0); Q.append({**v,'q':q,'ex':e+(v['ex']-e0)*f,'low':e-(e0-v['low'])*f})
    ctl.append(100*corre_(sorted(Q,key=lambda v:v['q'])).R.mean())
pickle.dump(VAR,open(f'/tmp/claude-0/s/006726243663/scratchpad/ote_{s}.pkl','wb')); print(f'=== {s} {T[0].date()}..{T[-1].date()} senales {len(SG)} | control al azar liquidez: {np.mean(ctl):+.1f} pips (max {max(ctl):+.1f})')
for (h,m),p in VAR.items():
    if len(p)<20: print(h,m,len(p)); continue
    r=p.R; mid=p.t.min()+(p.t.max()-p.t.min())/2; a=r[p.t<SPL].mean(); b=r[p.t>=SPL].mean(); t=r.mean()/r.std()*len(r)**.5; y=(p.t.max()-p.t.min()).days/365.25; e=(1+.005*r).cumprod(); d=(1-e/e.cummax().clip(lower=1)).max()
    print(f"{h:10} {m:16} n {len(r):4} ({len(r)/y:.0f}/a) {100*r.mean():+6.1f} pips t {t:+.2f} win {100*(r>0).mean():.0f} rr {p.rr.median():.1f} | antes {100*a:+.0f} desp {100*b:+.0f} | pips/a {100*r.sum()/y:+.0f} dd.5 {100*d:.1f}"+('  <<<' if t>=2 and a>0 and b>0 else ''))
