import sys,os; src=open('/tmp/claude-0/s/006726243663/scratchpad/sim/gft4.py').read().split('for nom,w in')[0].replace('/ops4.pkl','/ops7.pkl'); exec(src)
N=dict(USTEC='USTEC sesion',UDIA='USTEC retroceso',SPS='US500 sesion',US500='US500 retroceso',ORO='oro',BTC='BTC')
D=pd.DataFrame({k:pd.Series({}) for k in N},dtype=float)
D=pd.concat({k:pd.Series([o[2] for o in ops if o[1]==k and o[0]>=A],index=[o[4].tz_convert(None).normalize() for o in ops if o[1]==k and o[0]>=A]).groupby(level=0).sum() for k in N},axis=1).reindex(cal).fillna(0)
print('corr diaria\n',D.corr().round(2).to_string()); print('mensual\n',D.resample('ME').sum().corr().round(2).to_string())
def serie(w):
    ab=[];rows={}
    for t,k,R,mr,x in sorted(ops):
        if t<A or w.get(k,0)==0 or(k=='BTC' and finde(t)): continue
        ab=[z for z in ab if z[0]>t]
        if sum(z[1] for z in ab)+w[k]>.999: continue
        ab.append((x,w[k])); f=x.tz_convert(None).normalize(); f=cal[min(cal.searchsorted(f),len(cal)-1)]; rows[f]=rows.get(f,0)+R*w[k]*1000
    return pd.Series(rows).sort_index().reindex(cal,fill_value=0.)
def rep(n,ws):   # ws: una cartera por cuenta; todas las cuentas a la vez
    tot=0;q=0;cr=0;pz=[];ddm=0;pd_=0;l=[]
    for w in ws:
        d=serie(w); e=d.cumsum(); fu=retiros.una_cuenta(d,'colchon1000',cal[0]); v=[retiros.una_cuenta(d[d.index<a+pd.Timedelta(days=365)],'colchon1000',a) for a in st0]
        tot+=fu['total'];q+=fu['n'];cr+=fu['quemada'] is not None; ddm=max(ddm,(e.cummax().clip(lower=0)-e).max()/1000); pd_=min(pd_,d.min()/1000); l.append((sum(z['total'] for z in v)/len(v),sum(z['total']>0 for z in v),sum(bool(z['quemada']) for z in v)))
    k=len(ws); print(f'{n}: {k} cuentas, retirado {tot:.0f} ({tot/k:.0f} por cuenta), retiros {q}, quemadas {cr}, peor caida {ddm:.1f}, peor dia {pd_:.2f}; 12m por cuenta: media ${np.mean([z[0] for z in l]):.0f}, con retiro {[z[1] for z in l]} de {len(st0)}, quemadas {[z[2] for z in l]}')
T=dict(USTEC=.25,ORO=.35,BTC=.25)
rep('juntos los 3',[T]*1); rep('juntos sin BTC',[dict(USTEC=.25,ORO=.35)]); rep('juntos sin BTC mas',[dict(USTEC=.4,ORO=.45)])
for f in(1,1.5,2): rep(f'uno por cuenta x{f}',[dict(USTEC=.25*f),dict(ORO=.35*f),dict(BTC=.25*f)])
rep('uno por cuenta .45/.5/.6',[dict(USTEC=.45),dict(ORO=.5),dict(BTC=.6)])
for k,z in(('USTEC',(.3,.4,.5,.6,.75)),('ORO',(.4,.5,.6,.75)),('BTC',(.4,.6,.8)),('SPS',(.25,.4,.5))):
    for w in z: rep(f'{k} {w}',[{k:w}])
# cuenta real: sacar liquidez
def real(w,ini,pol,sub=None):
    b=pk=ini;out=0;dd=0;s=dict(losses=0,peak=ini);m=None;base=ini;hi=ini;tw=ini;tpk=ini;tdd=0
    for t,k,R,mr,x in ops:
        if t<A or w.get(k,0)==0 or(k=='ORO' and b<5000): continue
        mm=(x.year,(x.month-1)//3 if pol[0]=='trim' else x.month)
        if m is not None and mm!=m and b>hi and pol[1]>0 and b>=pol[2]:
            q=pol[1]*(b-hi); b-=q; out+=q; s['peak']=max(b,s['peak']-q); 
        if m is not None and mm!=m: hi=max(hi,b)
        m=mm; b=step(b,R,mr,w[k]/100,s); pk=max(pk-0,b); tw=b+out; tpk=max(tpk,tw); tdd=max(tdd,1-tw/tpk)
        dd=max(dd,1-b/pk)
    return b,out,b+out,tdd
W=dict(USTEC=1.5,UDIA=1.5,ORO=1,BTC=3)
for ini in(2500,100000):
  for wn,ww in(('con BTC',W),('sin BTC',dict(USTEC=1.5,UDIA=1.5,ORO=1)),('sin BTC + US500 .5/.5',dict(USTEC=1.5,UDIA=1.5,ORO=1,SPS=.5,US500=.5))):
    for pol in(('mes',0,0),('mes',.2,0),('mes',.3,0),('mes',.5,0),('trim',.3,0)): r=real(ww,ini,pol); print(ini,wn,pol[0],f'{pol[1]:.0%}','queda %.0f retirado %.0f total %.0f caida total %.1f%%'%(r[0],r[1],r[2],100*r[3]))
