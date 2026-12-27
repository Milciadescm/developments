import pandas as pd,numpy as np,pickle
p='/root/.claude/uploads/4fa68b6f-26b2-507c-9bf0-9acbd1c86184/7b1024bb-testergraph.report.2026.12.27.csv'
raw=open(p,'rb').read(); import io
txt=raw.decode('utf-16' if raw[:2] in(b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig')
d=pd.read_csv(io.StringIO(txt),sep='\t'); d.columns=['t','b','e','l']; d.t=pd.to_datetime(d.t); 
# cada cambio de saldo = una operacion (la fila de apertura ya trae el saldo del cierre)
c=d[d.b.diff()!=0].iloc[1:]; prev=d.b.shift()[c.index]; r=(c.b/prev-1)*100
x=pd.DataFrame(dict(t=c.t.values,r=r.values,usd=(c.b-prev).values))
R=x.r/.5
def s(q,n): print(n,len(q),'R %.3f t %.2f win %.0f'%(q.mean(),q.mean()/q.std()*len(q)**.5,100*(q>0).mean()))
print(d.iloc[-1].tolist(),'peor/mejor %',x.r.min(),x.r.max(),'percentil10',x.r.quantile([.05,.1,.25]).round(2).tolist())
s(R,'todo'); s(R[x.t<'2022-09-01'],'2020-ago22 no usado'); s(R[x.t>='2022-11-01'],'nov22+'); s(R[x.t<'2025-08-19'],'antes'); s(R[x.t>='2025-08-19'],'desp')
print(pd.DataFrame(dict(n=R.groupby(x.t.dt.year).size(),R=R.groupby(x.t.dt.year).sum().round(1))).T.to_string())
eq=d.b; print('caida saldo %.2f equity %.2f'%(100*(1-eq/eq.cummax()).max(),100*(1-d.e/d.b.cummax()).max())); y=(d.t.iloc[-1]-d.t.iloc[0]).days/365.25; print('anual %.1f ops/a %.0f'%(100*((d.b.iloc[-1]/1e4)**(1/y)-1),len(x)/y))
ops=pickle.load(open('/tmp/claude-0/s/006726243663/scratchpad/ops.pkl','rb'))
g=pd.DataFrame([(o[0],o[2]) for o in ops if o[1]=='ORO'],columns=['t','R']); g['d']=(g.t.dt.tz_convert('America/New_York')+pd.Timedelta(hours=7)).dt.date
x['d']=x.t.dt.date; x['R']=R; print('py',g.t.min(),g.t.max(),len(g)); m=x[x.d>=g.d.min()].merge(g,on='d',how='outer',suffixes=('_mt5','_py'),indicator=True); print(m._merge.value_counts().to_dict(),'corr',m.R_mt5.corr(m.R_py),'medias',m[m._merge=='both'][['R_mt5','R_py']].mean().round(3).tolist()); print(m[m._merge!='both'][['d','R_mt5','R_py']].head(12).to_string()); x.to_pickle('/tmp/claude-0/s/006726243663/scratchpad/oro_mt5.pkl')
b=pd.DataFrame([(o[0],o[2]) for o in ops if o[1]=='BTC' and o[0]>=pd.Timestamp('2020-01-01',tz='UTC')],columns=['t','R']); 
for w in(3,4.5): 
    e=1e4*(1+w/100*b.R).cumprod(); print('BTC',w,len(b),e.groupby(b.t.dt.year).last().round().to_dict())
q=b.R[b.t>='2025-04-15']; print('BTC desde abr 2025',len(q),q.sum().round(1))
