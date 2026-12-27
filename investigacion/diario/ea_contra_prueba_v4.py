import sys,os,subprocess; W=sys.argv[1]; src=open('/tmp/claude-0/s/006726243663/scratchpad/m2.py').read().split("if w=='sp':")[0]; sys.argv=['m2','none']; exec(src)
sys.path.insert(0,S_:='/tmp/claude-0/s/006726243663/scratchpad/mt'); import mt5sim,re
M=S_+'/'; B='descargas/CUETO_BOTS/'
def exp(x,f): x=x.copy(); x.insert(0,'t',((x.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(seconds=1))); x.to_csv(M+f,header=False,index=False)
def sim(b,dat,sym,des,dep,spr,vmin,tv,paso,env={}):
    h=mt5sim.construir(B+b+'.mq5'); o=subprocess.run([h,M+dat,sym,str(int(pd.Timestamp(des).timestamp())),str(dep),str(spr),str(vmin),str(tv),str(paso)],capture_output=True,text=True,env={**os.environ,**env}).stdout
    print('\n'.join(l[19:300] for l in o.splitlines() if re.search('RESUMEN|DETALLE|VEREDICTO|ERROR',l)),flush=True)
    r=[(m[1],m[2],float(m[3])) for m in re.finditer(r'OP (\S+ \S+) (\w+) .*?\((-?[\d.]+) % del saldo',o)]; return pd.DataFrame(r,columns=['t','lado','pct']).assign(t=lambda z:pd.to_datetime(z.t))
def comp(e,p,rk,n):
    e=e.assign(d=e.t.dt.normalize()); p=p.assign(d=p.t.dt.normalize()); p=p[p.d>=e.d.min()]; m=e.merge(p,on='d',how='outer',indicator=True); print(n,m._merge.value_counts().to_dict(),'corr %.3f'%m.pct.corr(m.R),'media EA %.3fR prueba %.3fR'%(m.pct.mean()/rk,m.R.mean())); 
b=None
if W=='us500':
    b=d1('US500'); I=ind(b); c=b.Close; p=corre(b,I['atr'],(I['rsi']<25)&(I['ibs']<.3)&(c>I['m200']),c>b.High.shift(),2,C0['US500'])
    e=sim('CC_US500','US500H4.csv','US500','2020-01-01',100000,.5,.01,1,240); comp(e,p,2,'US500'); sim('CC_US500','US500H4.csv','US500','2020-01-01',10000,.5,.01,1,240)
if W=='ustec':
    x=pd.read_csv('data/mt5/USTEC_H4.csv.gz',sep='\t'); b=d1('NAS100'); exp(b,'NASD1.csv'); I=ind(b); c=b.Close; p=corre(b,I['atr'],(I['rsi']<25)&(I['ibs']<.3)&(c>I['m200']),c>I['m5'],2,C0['NAS100'])
    e=sim('CC_USTEC','NAS100.csv','USTEC','2022-11-01',100000,1.5,.01,1,15,dict(D1=M+'NASD1.csv')); q=e[e.t.dt.hour<6]; comp(q,p,1.5,'USTEC diario'); e[e.t.dt.hour>=6].to_pickle(M+'u_ses.pkl'); q.to_pickle(M+'u_dia.pkl'); z=e[e.t.dt.hour>=6]; r=z.pct/1.5; print('sesion EA n',len(r),'R %.3f t %.2f'%(r.mean(),r.mean()/r.std()*len(r)**.5))
    sim('CC_USTEC','NAS100.csv','USTEC','2022-11-01',10000,1.5,.01,1,15,dict(D1=M+'NASD1.csv'))
if W=='gft': sim('GFT_USTEC','NAS100.csv','USTEC','2022-11-01',100000,1.5,.01,1,15); sim('GFT_USTEC','NAS100.csv','USTEC','2022-11-01',100000,3,.01,1,15)
if W=='plata':
    b=d1('XAGUSD'); g=d1('XAUUSD'); b=b[b.index>='2004-01-01']; exp(b[['Open','High','Low','Close']],'XAGD1.csv'); exp(g,'XAUD1.csv'); x=pd.read_csv('data/ic/XAGUSD_M15.csv',index_col=0,parse_dates=True)[['Open','High','Low','Close']]; x.index=x.index.tz_convert('America/New_York').tz_localize(None)+pd.Timedelta(hours=7); exp(x[~x.index.duplicated()],'XAG.csv')
    I=ind(b); c=b.Close; gc=g.Close.reindex(b.index,method='ffill'); gu=gc>gc.rolling(200).mean(); p=corre(b,I['atr'],(c>b.High.shift().rolling(10).max())&gu,c<0,2,C0['XAGUSD'],trail=3); pr('prueba 2004+',p); y=p.groupby(p.t.dt.year).R.agg(['size','sum']).round(1); print(y.T.to_string())
    k=np.sort(p.R)[::-1]; print('max',k[:5].round(1),'sin mejor %.3f sin 3 %.3f'%(k[1:].mean(),k[3:].mean())); pr('coste x3',corre(b,I['atr'],(c>b.High.shift().rolling(10).max())&gu,c<0,2,C0['XAGUSD']*3,trail=3))
    v=dict(D1=M+'XAGD1.csv',G1=M+'XAUD1.csv',DIG='3'); print(p.t.max(),x.index.min()); e=sim('CC_PLATA','XAG.csv','XAGUSD','2022-11-01',100000,.03,.01,5000,15,v); comp(e,p,1,'PLATA'); sim('CC_PLATA','XAG.csv','XAGUSD','2022-11-01',10000,.03,.01,5000,15,v); print(e.to_string())
