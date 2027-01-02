exec(open('/tmp/claude-0/s/006726243663/scratchpad/v3.py').read().split("for n,d,sp in")[0].replace("print('spread","0 and print('spread"))
import pickle
z=fiel(I,0,spcol=spI); z=z[z.t>='2025-01-01']
def sim(z,w,step,comp,brake,e=1e5,cap=None):
    l=0;o=[];sk=0;pk=e;dd=0;b0=e
    for t in z.itertuples():
        m=w*(e if comp else b0)*(.5 if brake and l>=2 else 1); lots=np.floor(m/t.r/step)*step
        if lots<step and cap and step*t.r<=cap*e: lots=step
        if lots<step: sk+=1; continue
        e+=lots*t.r*t.R; o.append(round(e)); l=l+1 if t.R<0 else 0; pk=max(pk,e); dd=max(dd,1-e/pk)
    return len(o),sk,round(e),'dd %.1f'%(100*dd),o
print('CC_BTC 2025-26 imagen 116.7k: paso .01',sim(z,.03,.01,1,1)); print('paso 1',sim(z,.03,1,1,1))
print('desde 2500, paso .01',sim(z,.03,.01,1,1,2500,.06)[:4],'paso 1',sim(z,.03,1,1,1,2500,.06)[:4])
zb=fiel(B,.0003); zb=zb[zb.t>='2020-01-01']; g=gft(B,zb); g=g[g.t<'2026']; print('GFT_BTC 2020-25 imagen ~100.37k: paso .01',sim(g,.0025,.01,0,0)[:4],'paso 1',sim(g,.0025,1,0,0))
o=pickle.load(open(S+'/ops4.pkl','rb')); D={k:pd.Series([a[2] for a in o if a[1]==k],pd.DatetimeIndex([pd.Timestamp(a[0]).tz_convert('UTC') for a in o if a[1]==k])) for k in('ORO','USTEC')}
D={k:v[v.index>='2022-11-01']*w for (k,v),w in zip(D.items(),(.35,.25))}
def roll(s,n):
    s=s.sort_index(); r=[]
    for t in pd.date_range('2022-11-01','2025-12-01',freq='MS',tz='UTC'): r.append(s[(s.index>=t)&(s.index<t+pd.DateOffset(years=1))].sum())
    r=np.array(r); print(n,'12 meses: mediana %.1f%% peor %.1f mejor %.1f positivos %d/%d >=3.75%%: %d'%(np.median(r),r.min(),r.max(),(r>0).sum(),len(r),(r>=3.75).sum()),'anual medio %.1f%%'%(s.sum()/4.1))
roll(D['ORO'],'GFT_ORO'); roll(D['USTEC'],'GFT_USTEC'); roll(pd.concat(D.values()),'oro+USTEC')
