import sys,os; sys.path.insert(0,'/home/user/developments'); import numpy as np,pandas as pd,pickle
S='/tmp/claude-0/s/006726243663/scratchpad'; ap=pd.read_csv
from fibfvg.framework import h4
def carga(f):
    d=ap(f,index_col=0,parse_dates=True); d.index=d.index.tz_convert('America/New_York').as_unit('ns'); return d[~d.index.duplicated()]
NS=10**9; H24=86400*NS
def fiel(d,spr,uno=True,k3=True,tgt=2.,finde=True,maxh=24,spcol=None):
    H,L,C,O=(d[c].values for c in('High','Low','Close','Open')); T=d.index.asi8; g=h4(d[['Open','High','Low','Close']]); GH,GC=g.High.values,g.Close.values; GT=g.index.asi8
    x=d.copy(); x.index=x.index.tz_localize(None)+pd.Timedelta(hours=6); wk=x.groupby(x.index.to_period('W-SUN')).agg(H=('High','max'),L=('Low','min')); eq=((wk.H+wk.L)/2).shift(); 
    per=pd.Series(x.index.to_period('W-SUN')).map(eq).values; sen=[]
    for i in range(2,len(g)-2):
        if not(GH[i]>GH[i-2:i].max() and GH[i]>=GH[i+1:i+3].max()): continue
        n=GH[i]; tav=GT[i+2]+4*3600*NS
        if GC[i+2]>=n: continue
        j0=np.searchsorted(T,tav); jf=np.searchsorted(T,tav+5*H24); w=np.where(H[j0:jf]>=n)[0]
        if not len(w): continue
        j=j0+w[0]
        if j<8 or not n>per[j]: continue
        ref=L[j-8:j].min(); m=next((q for q in range(j,min(j+8,len(C)-1)) if C[q]<ref),None)
        if m is None: continue
        sen.append((m,H[j:m+1].max(),n))
    sen.sort(); out=[]; libre=-1
    for m,st,n in sen:
        if uno and m+1<=libre: continue
        e=O[m+1] if uno else C[m]; sp=spcol[m+1] if spcol is not None else spr*e; r=st-e
        if r<=(3*sp if k3 else 0): continue
        R=None; q=m+1; tgtp=e-tgt*r
        for q in range(m+1,min(m+1+int(maxh*4),len(H))):
            if H[q]+sp>=st: R=-1; break           # el stop de una venta salta con el ask
            if L[q]+sp<=tgtp: R=tgt; break
        if R is None: R=(e-C[q]-sp)/r
        libre=q; out.append((d.index[m+1],R,r,e,sp))
    return pd.DataFrame(out,columns=['t','R','r','e','sp'])
def s(n,z):
    if len(z)<8: print(n,len(z)); return
    R=z.R; A=pd.Timestamp('2025-08-19',tz='UTC'); a=R[z.t<A]; b=R[z.t>=A]; y=(z.t.max()-z.t.min()).days/365.25
    print(f"{n}: n {len(R)} ({len(R)/y:.0f}/a) R {R.mean():+.3f} t {R.mean()/R.std()*len(R)**.5:.2f} win {100*(R>0).mean():.0f} antes {a.mean():+.2f} desp {b.mean():+.2f} ({len(b)}) | "+' '.join(f'{k%100}:{v:+.0f}' for k,v in R.groupby(z.t.dt.year).sum().items()))
if __name__=='__main__':
    B=carga('data/largo/BTCUSDT_M15.csv'); B=B[B.index>='2017-12-01']; I=carga('data/ic/BTCUSD_M15.csv'); print(I.columns.tolist(),I.index[0],I.index[-1],I.Spread.quantile([.1,.5,.9]).tolist(),I.Close.iloc[-1])
    ops=pickle.load(open(S+'/ops.pkl','rb')); v=pd.DataFrame([(o[0],o[2]) for o in ops if o[1]=='BTC'],columns=['t','R']); s('prueba anterior',v); print('misma hora repetidas',v.t.duplicated().sum(),'separadas <24h',(v.t.diff()<pd.Timedelta(hours=24)).sum())
    for n,kw in(('fiel sp 0.03%',{}),('sin filtro 3sp',dict(k3=False)),('sin limite de una',dict(uno=False)),('ninguno',dict(uno=False,k3=False))): z=fiel(B,.0003,**kw); s('Binance '+n,z[z.t>='2018-01-01']); s('    desde 2020',z[z.t>='2020-01-01'])
    sp=I.Spread.values*.01
    for n,kw in(('fiel',{}),('sin filtro 3sp',dict(k3=False))): s('IC '+n,fiel(I,0,spcol=sp,**kw))
    z=fiel(B,.0003); s('Binance mismas fechas IC',z[z.t>=I.index[0]])
    z=z[z.t>='2020-01-01']
    e=1e4;l=0;pk=e;h={}
    for t in z.itertuples():
        f=.045*(.5 if l>=2 else 1)
        if e<.8*pk: f=.006
        e*=1+f*t.R; pk=max(pk,e); l=l+1 if t.R<0 else 0; h[t.t.year]=round(e)
    print('EA 4.5% con freno desde 10000',h)
