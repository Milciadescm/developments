import sys; src=open('/tmp/claude-0/s/006726243663/scratchpad/m2.py').read().split("if w=='sp':")[0]; sys.argv=['m2','none']; exec(src)
ops=pickle.load(open('/tmp/claude-0/s/006726243663/scratchpad/ops4.pkl','rb')); A=pd.Timestamp('2022-11-01',tz='UTC'); Y=(pd.Timestamp('2026-12-05',tz='UTC')-A).days/365.25
b=d1('XAGUSD'); g=d1('XAUUSD'); b=b[b.index>='2004-01-01']; I=ind(b); gc=g.Close.reindex(b.index,method='ffill'); p=corre(b,I['atr'],(b.Close>b.High.shift().rolling(10).max())&(gc>gc.rolling(200).mean()),b.Close<0,2,C0['XAGUSD'],trail=3)
D={k:pd.DataFrame([(o[0],o[2]) for o in ops if o[1] in v and o[0]>=A],columns=['t','R']) for k,v in dict(USTEC=('USTEC','UDIA'),US500=('US500',),ORO=('ORO',),BTC=('BTC',)).items()}
q=p.assign(t=p.t.dt.tz_localize('UTC')); D['PLATA']=q[q.t>=A]
for k,z in D.items():
    z=z.sort_values('t'); c=100*z.R.cumsum(); print(k,'n/a %.0f'%(len(z)/Y),'pips/op %.0f'%(100*z.R.mean()),'PIPS/ANIO %.0f'%(100*z.R.sum()/Y),'peor racha %.0f'%(c-c.cummax().clip(lower=0)).min(),(100*z.R.groupby(z.t.dt.year).sum()).round().astype(int).to_dict())
print('plata 2005+ pips/anio %.0f'%(100*p.R.sum()/21.9),'2013-24 %.0f'%(100*p.R[(p.t>='2013')&(p.t<'2025')].sum()/12))
