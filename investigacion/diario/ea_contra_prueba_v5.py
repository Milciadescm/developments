import sys; Q=sys.argv[1]; src=open('/tmp/claude-0/s/006726243663/scratchpad/m7.py').read().split("\nif W=='sp':")[0]; sys.argv=['m7','none']; exec(src)
c4=open('/tmp/claude-0/s/006726243663/scratchpad/cmp4.py').read(); a=c4.index("sys.path.insert"); z=c4.index("b=None"); exec("import re,subprocess\n"+c4[a:z].replace("B='descargas/CUETO_BOTS/'","B='descargas/CUETO_PRUEBAS/'"))
def exact(e,p,rk,n):
    e=e.assign(k=e.t.dt.floor('15min')); p=p.assign(k=p.t+pd.Timedelta(hours=7)); p=p[p.k>=e.k.min()]; m=e.merge(p[['k','R']],on='k',how='outer',indicator=True); print(n,m._merge.value_counts().to_dict(),'corr %.3f'%m.pct.corr(m.R),'EA %.3fR t %.2f prueba %.3fR'%(m.pct.mean()/rk,e.pct.mean()/e.pct.std()*len(e)**.5,m.R.mean()))
if Q=='sp':
    b=d1('US500'); exp(b[['Open','High','Low','Close']],'SPD1.csv'); v=dict(D1=M+'SPD1.csv',G1=M+'NAS100.csv')
    e=sim('CC_US500','US500.csv','US500','2022-11-01',100000,.5,.01,1,15,v); s=e[e.t.dt.hour>=6]; d=e[e.t.dt.hour<6]; exact(s,cruz2(m15('NAS100'),m15('US500')),1,'SESION')
    I=ind(b); c=b.Close; comp(d,corre(b,I['atr'],(I['rsi']<25)&(I['ibs']<.3)&(c>I['m200']),c>b.High.shift(),2,C0['US500']),1,'RETROCESO'); print('pips/anio',round(100*e.pct.sum()/1/4.1),(100*e.pct.groupby(e.t.dt.year).sum()).round().to_dict()); sim('CC_US500','US500.csv','US500','2022-11-01',100000,1.0,.01,1,15,v); sim('CC_US500','US500.csv','US500','2022-11-01',10000,.5,.01,1,15,v)
if Q=='pl':
    b=d1('XAGUSD'); g=d1('XAUUSD'); b=b[b.index>='2004-01-01']; I=ind(b); c=b.Close; gc=g.Close.reindex(b.index,method='ffill'); p=capas(b,I['atr'],(c>b.High.shift().rolling(10).max())&(gc>gc.rolling(200).mean()),c<0,2,C0['XAGUSD'],3,2.5,.5)
    v=dict(D1=M+'XAGD1.csv',G1=M+'XAUD1.csv',DIG='3'); e=sim('CC_PLATA','XAG.csv','XAGUSD','2022-11-01',100000,.03,.01,5000,15,v); comp(e,p,.5,'PLATA'); print('pips/anio',round(100*e.pct.sum()/.5/4.1),(100*e.pct.groupby(e.t.dt.year).sum()/.5).round().to_dict())
if Q=='nq':
    v=dict(D1=M+'NASD1.csv'); e=sim('CC_USTEC','NAS100.csv','USTEC','2022-11-01',100000,1.5,.01,1,15,v); print('pips/anio',round(100*e.pct.sum()/1.5/4.1),(100*e.pct.groupby(e.t.dt.year).sum()/1.5).round().to_dict()); sim('GFT_USTEC','NAS100.csv','USTEC','2022-11-01',100000,1.5,.01,1,15)
