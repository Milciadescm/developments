import pickle,pandas as pd,numpy as np,re; S='/tmp/claude-0/s/006726243663/scratchpad/'
base=[o for o in pickle.load(open(S+'ops4.pkl','rb')) if o[1]!='US500']
def add(s,k,key):
    v=pickle.load(open(S+f'ote_{s}.pkl','rb'))[key]; f=lambda t:(t-pd.Timedelta(hours=7)).tz_localize('America/New_York',ambiguous=True,nonexistent='shift_forward').tz_convert('UTC'); mult={'XAUUSD':1.,'BTCUSD':.01}.get(s,.01); return [(f(r.t),k,r.R,r.rk*mult,f(r.ts)) for r in v.itertuples()]
for f,m,o in(('real','REAL_5dias','ote_real.pkl'),('gft','GFT_24h','ote_gft.pkl')):
    z=base+add('NAS100','OTE_NQ',(m,'liquidez'))+add('NAS100','OTE_NQT',(m,'liq+tend'))+add('XAUUSD','OTE_ORO',(m,'liq+NY'))+add('US500','OTE_SP',(m,'liquidez'))+add('BTCUSD','OTE_BTC',(m,'liq+OTE+tend')); z.sort(key=lambda q:q[4]); pickle.dump(z,open(S+o,'wb'))
for k in(('REAL_5dias','liquidez'),('REAL_5dias','liq+tend'),('GFT_24h','liquidez'),('GFT_24h','liq+tend')):
    p=pickle.load(open(S+'ote_NAS100.pkl','rb'))[k]; r=np.sort(p.R)[::-1]; u=pickle.load(open(S+'ses.pkl','rb')) if 0 else None; print('NQ',k,'mejores',r[:5].round(1),'sin 3 %+.0f sin 5 %+.0f'%(100*r[3:].mean(),100*r[5:].mean()),'compras %+.0f ventas %+.0f'%(100*p.R[p.dr>0].mean(),100*p.R[p.dr<0].mean()),(100*p.R.groupby(p.t.dt.year).sum()).round().astype(int).to_dict())
W0=dict(USTEC=1.5,UDIA=1.5,ORO=1,BTC=3)
s=open(S+'sim/real5.py').read().split('print({k')[0]; s=re.sub(r"ops=\[o for o.*?\];","ops=pickle.load(open(S+'/ote_real.pkl','rb'));",s); exec(s)
print('\nREAL $2,500 nov 2022 - dic 2026')
for n,e in(('actual',{}),('+NQ .5%',dict(OTE_NQ=.5)),('+NQ 1%',dict(OTE_NQ=1)),('+NQ tend .5%',dict(OTE_NQT=.5)),('+NQ tend 1%',dict(OTE_NQT=1)),('+ORO NY .5%',dict(OTE_ORO=.5)),('+US500 .5%',dict(OTE_SP=.5)),('+BTC .5%',dict(OTE_BTC=.5)),('+los 4 .5%',dict(OTE_NQ=.5,OTE_ORO=.5,OTE_SP=.5,OTE_BTC=.5))):
    for ini in(2500,100000):
        b,d,m,an=sim({**W0,**e},ini); print(f'{n:14} {ini} -> {b:,.0f} caida {100*d:.1f}% ops/a {m/Y:.0f}',an)
S='/tmp/claude-0/s/006726243663/scratchpad/'; print(); g=open(S+'sim/gft4.py').read().replace('/ops4.pkl','/ote_gft.pkl'); i=g.index('for w in(dict('); j=g.index('):\n',i); B='USTEC=.25,ORO=.35,BTC=.25'; g=g[:i]+f'for w in(dict({B}),dict({B},OTE_NQ=.1),dict({B},OTE_NQ=.15),dict({B},OTE_NQT=.15),dict({B},OTE_ORO=.1),dict({B},OTE_SP=.1),dict({B},OTE_BTC=.1),dict({B},OTE_NQ=.05,OTE_ORO=.05,OTE_SP=.05,OTE_BTC=.05))'+g[j:]; g=re.sub(r"'retiros',fu\['pagos'\]","'retiros',len(fu['pagos']),'suma',round(sum(z[1] for z in fu['pagos']))",g); exec(g)
