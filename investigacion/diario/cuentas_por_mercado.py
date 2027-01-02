import sys,os; src=open('/tmp/claude-0/s/006726243663/scratchpad/sim/gft4.py').read().split('for nom,w in')[0].replace('/ops4.pkl','/ops7.pkl'); exec(src)
N=dict(USTEC='USTEC sesion',UDIA='USTEC retroceso',SPS='US500 sesion',US500='US500 retroceso',ORO='oro',BTC='BTC')
D=pd.DataFrame({k:pd.Series({}) for k in N},dtype=float)
D=pd.concat({k:pd.Series([o[2] for o in ops if o[1]==k and o[0]>=A],index=[o[4].tz_convert(None).normalize() for o in ops if o[1]==k and o[0]>=A]).groupby(level=0).sum() for k in N},axis=1).reindex(cal).fillna(0)
def serie(w):
    ab=[];rows={}
    for t,k,R,mr,x in sorted(ops):
        if t<A or w.get(k,0)==0 or(k=='BTC' and finde(t)): continue
        ab=[z for z in ab if z[0]>t and z[2]!=k]
        if sum(z[1] for z in ab)+w[k]>.999: continue
        ab.append((x,w[k],k)); f=x.tz_convert(None).normalize(); f=cal[min(cal.searchsorted(f),len(cal)-1)]; rows[f]=rows.get(f,0)+R*w[k]*1000
    return pd.Series(rows).sort_index().reindex(cal,fill_value=0.)
def rep(n,ws):   # ws: una cartera por cuenta; todas las cuentas a la vez
    tot=0;q=0;cr=0;pz=[];ddm=0;pd_=0;l=[]
    for w in ws:
        d=serie(w); e=d.cumsum(); fu=retiros.una_cuenta(d,'colchon1000',cal[0]); v=[retiros.una_cuenta(d[d.index<a+pd.Timedelta(days=365)],'colchon1000',a) for a in st0]
        tot+=fu['total'];q+=fu['n'];cr+=fu['quemada'] is not None; ddm=max(ddm,(e.cummax().clip(lower=0)-e).max()/1000); pd_=min(pd_,d.min()/1000); l.append((sum(z['total'] for z in v)/len(v),sum(z['total']>0 for z in v),sum(bool(z['quemada']) for z in v)))
    k=len(ws); print(f'{n}: {k} cuentas, retirado {tot:.0f} ({tot/k:.0f} por cuenta), retiros {q}, quemadas {cr}, peor caida {ddm:.1f}, peor dia {pd_:.2f}; 12m por cuenta: media ${np.mean([z[0] for z in l]):.0f}, con retiro {[z[1] for z in l]} de {len(st0)}, quemadas {[z[2] for z in l]}')
T=dict(USTEC=.25,ORO=.35,BTC=.25)

for n,w in(('USTEC+oro+BTC',T),('USTEC+oro',dict(USTEC=.25,ORO=.35)),('USTEC+oro .4/.45',dict(USTEC=.4,ORO=.45)),('USTEC+oro .35/.5',dict(USTEC=.35,ORO=.5))): rep(n,[w])
for k,z in(('USTEC',(.25,.4,.5,.6)),('ORO',(.35,.5,.6,.75)),('SPS',(.1,.25,.4)),('BTC',(.25,.6,.9))):
    for w in z: rep(f'{k} {w}',[{k:w}])
rep('3 cuentas juntas USTEC+oro',[dict(USTEC=.25,ORO=.35)]*3); rep('2 cuentas juntas USTEC+oro .4/.45',[dict(USTEC=.4,ORO=.45)]*2); rep('2 cuentas: USTEC .5 / oro .6',[dict(USTEC=.5),dict(ORO=.6)])
