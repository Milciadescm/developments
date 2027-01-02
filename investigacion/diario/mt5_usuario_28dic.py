import sys; QQ=sys.argv[1]; sys.argv=['x','x']; exec(open('/tmp/claude-0/s/006726243663/scratchpad/c6.py').read()); Q=QQ
U=pd.read_csv(S+f'/u_{Q}.csv',parse_dates=['t']) if 'S' in globals() else pd.read_csv(f'/tmp/claude-0/s/006726243663/scratchpad/u_{Q}.csv',parse_dates=['t'])
def cmpx(e,n):
    a=e.groupby(e.t.dt.date).pct.sum(); b=U.groupby(U.t.dt.date).r.sum(); print(n,'dias bot',len(a),'dias usuario',len(b),'comunes',len(a.index.intersection(b.index)),'corr %.3f'%pd.concat([a,b],axis=1).dropna().corr().iloc[0,1],'solo bot',[str(x) for x in a.index.difference(b.index)][:25],'solo usuario',[str(x) for x in b.index.difference(a.index)][:12])
if Q=='USTEC':
    e=sim('REAL/CC_USTEC','NAS100.csv','USTEC','2025-01-01',100000,1.5,.01,1,15,n); x=e[e.t.dt.hour>=6]; print(len(x),len(e)-len(x),'sesion suma %.1f dip %.1f'%(x.pct.sum(),e.pct.sum()-x.pct.sum())); cmpx(x,'sesion')
    e=sim('REAL/CC_USTEC','NAS100.csv','USTEC','2025-01-01',100000,1.5,.01,1,15); cmpx(e,'sin D1')
else:
    e=sim('REAL/CC_US500','US500.csv','US500','2025-01-01',100000,.5,.01,1,15,sp); x=e[e.t.dt.hour>=6]; print(len(x),len(e)-len(x),'sesion %.1f dip %.1f'%(x.pct.sum(),e.pct.sum()-x.pct.sum())); cmpx(x,'senal Nasdaq')
    e=sim('REAL/CC_US500','US500.csv','US500','2025-01-01',100000,.5,.01,1,15); cmpx(e,'sin Nasdaq')
