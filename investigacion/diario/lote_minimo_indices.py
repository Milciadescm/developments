import pandas as pd,numpy as np,glob
from functools import reduce
from math import gcd
R='/home/user/developments/'
for n,k,f in(('8aafa635','US500','US500'),('14a58d46','USTEC','NAS100')):
    p=glob.glob(f'/root/.claude/uploads/*/{n}*')[0]; raw=open(p,'rb').read(2); x=pd.read_csv(p,sep='\t',encoding='utf-16' if raw in(b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'); x.columns=['t','b','e','d']; x['t']=pd.to_datetime(x.t)
    m=pd.read_csv(R+f'data/ic/{f}_M5.csv',index_col=0,parse_dates=True); m.index=m.index.tz_convert('America/New_York').tz_localize(None)+pd.Timedelta(hours=7)
    c=x[x.b.diff().fillna(0)!=0].index; o=[]
    prev=100000.
    for t,b in x.groupby('b',sort=False).last().t.items(): pass
    g=x.groupby((x.b!=x.b.shift()).cumsum())
    for _,q in g:
        if q.b.iloc[0]==prev: continue
        # la fila donde cambia el saldo es la entrada+; ultima fila del grupo = cierre
        t0=q.t.iloc[0]; t1=q.t.iloc[2] if len(q)>=3 else q.t.iloc[-1]; ld=q.d.max(); pnl=q.b.iloc[0]-prev; eq=prev; prev=q.b.iloc[0]
        try: px=m.Close[:t1].iloc[-1]
        except: continue
        o.append((t0,t1,pnl,ld,ld*eq/px))
    d=pd.DataFrame(o,columns=['t0','t1','pnl','load','u']); u=d[d.u>0].u; print(k,'unidades de margen (load*saldo/precio)',np.round(np.sort(u.values),4)[::6])
    v=d[(d.t1.dt.hour==22)&(d.t1.dt.minute==59)]; L=[]
    for r in v.itertuples():
        # entrada = apertura de la vela M15 en curso
        e=r.t0.floor('15min'); w=m[(m.index>=e-pd.Timedelta(hours=3))&(m.index<r.t1)]
        if len(w)==0: continue
        L.append((r.t0,r.pnl,r.load,round(r.u,4),*[round(abs(r.pnl/(w.Close.iloc[-1]-m.Open[a])),2) if a in m.index and abs(w.Close.iloc[-1]-m.Open[a])>10 else None for a in(e,e-pd.Timedelta(minutes=15))]))
    print(pd.DataFrame(L,columns=['t0','pnl','load','u','lotes_e','lotes_e-15']).to_string())
    print('mcd pnl centavos',reduce(gcd,[int(round(abs(z)*100)) for z in d.pnl]))
