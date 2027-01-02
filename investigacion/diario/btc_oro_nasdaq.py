# BTC frente a oro y Nasdaq: correlacion, adelanto, volatilidad y precio de BTC en onzas. Cierres a las 17:00 NY (servidor = NY+7)
import pandas as pd,numpy as np,glob
U='/root/.claude/uploads/*/'
def mt(p):
    d=pd.read_csv(glob.glob(U+p)[0],sep='\t'); d.columns=[x.strip('<>') for x in d.columns]; d.index=pd.to_datetime(d.DATE+' '+d.TIME); d=d[['OPEN','HIGH','LOW','CLOSE']].astype(float); d.columns=list('ohlc'); return d
dia=lambda d:d.groupby(d.index.normalize()).agg({'o':'first','h':'max','l':'min','c':'last'})
G=dia(mt('7e1d8382-XAUUSD_H4_*.csv')); N=dia(mt('3a78ed2e-USTEC_H1_*.csv'))
b=pd.read_pickle('/tmp/claude-0/s/006726243663/scratchpad/btc_h1.pkl'); b.index=(b.index.tz_convert('America/New_York').tz_localize(None)+pd.Timedelta(hours=7)); B=dia(b)
x=pd.concat({'btc':B.c,'oro':G.c,'nas':N.c},axis=1).dropna(); x=x[x.index.dayofweek<5]; r=np.log(x).diff().dropna(); print('dias',len(r),x.index[0].date(),x.index[-1].date())
print('CORRELACION diaria'); print(pd.DataFrame({'btc-oro':r.btc.groupby(r.index.year).corr(r.oro),'btc-nas':r.btc.groupby(r.index.year).corr(r.nas),'oro-nas':r.oro.groupby(r.index.year).corr(r.nas)}).round(2).T.to_string())
for n,f in(('diaria',None),('semanal','W-FRI'),('mensual','ME')):
    q=r if f is None else np.log(x.resample(f).last()).diff().dropna(); c=q.corr(); print(n,len(q),'btc-oro %.2f btc-nas %.2f | desde 2022 %.2f %.2f'%(c.btc.oro,c.btc.nas,q['2022':].btc.corr(q['2022':].oro),q['2022':].btc.corr(q['2022':].nas)),'margen de azar +-%.2f'%(2/len(q)**.5))
import numpy.linalg as L
z=(r-r.mean())/r.std(); A=np.c_[z.oro,z.nas]; co=L.lstsq(A,z.btc,rcond=None)[0]; print('BTC explicado por oro+nas R2 %.1f%%, solo oro %.1f%%, solo nas %.1f%%'%(100*(1-((z.btc-A@co)**2).mean()),100*r.btc.corr(r.oro)**2,100*r.btc.corr(r.nas)**2))
print('ADELANTO (oro de hoy -> BTC despues)')
for k in(1,2,5,10,20,40,60,90):
    f=np.log(x.btc).shift(-k)-np.log(x.btc); p=np.log(x.oro)-np.log(x.oro).shift(k); m=pd.concat([p,f],axis=1).dropna(); c=m.iloc[:,0].corr(m.iloc[:,1]); e=len(m)/k; m2=m['2022':]; print('  %2d dias: corr %+.2f (azar +-%.2f) | 2017-21 %+.2f 2022+ %+.2f'%(k,c,2/e**.5,m[:'2021'].iloc[:,0].corr(m[:'2021'].iloc[:,1]),m2.iloc[:,0].corr(m2.iloc[:,1])))
print('VOLATILIDAD: rango diario mediano % y en pips')
for n,d,pip in(('btc',B[B.index.dayofweek<5],1),('oro',G,.1),('nas',N,.1)):
    R=(d.h-d.l)[x.index[0]:]; P=100*R/d.o; y=P.index.year; print(' ',n,'pct',P.groupby(y).median().round(2).to_dict(),'| pips dic 2026',round((R/pip)['2026-10':].median()))
V=x.btc/x.oro; print('ONZAS DE ORO POR BTC'); print(' fin de anio',V.groupby(V.index.year).last().round(1).to_dict(),'max',V.max().round(1),V.idxmax().date(),'| ultimo dato comun',V.index[-1].date(),round(V.iloc[-1],1),'hoy aprox %.1f'%(47010/3577.9))
lv=np.log(V); dv=lv-lv.rolling(200).mean()
for k in(20,60):
    f=np.log(x.btc).shift(-k)-np.log(x.btc); m=pd.concat([dv,f],axis=1).dropna().iloc[::k]; lo=m[m.iloc[:,0]<m.iloc[:,0].quantile(.25)].iloc[:,1]; hi=m[m.iloc[:,0]>m.iloc[:,0].quantile(.75)].iloc[:,1]; print('  BTC barato en oro -> %d dias: sube %.0f%% mediana %+.1f%% (n %d) | caro: sube %.0f%% mediana %+.1f%% (n %d) | todos sube %.0f%% %+.1f%%'%(k,100*(lo>0).mean(),100*lo.median(),len(lo),100*(hi>0).mean(),100*hi.median(),len(hi),100*(m.iloc[:,1]>0).mean(),100*m.iloc[:,1].median()))
# barridas a la vez: dia en que se supera el maximo de 3 dias y se cierra debajo
sw=lambda d:((d.h>d.h.rolling(3).max().shift())&(d.c<d.h.rolling(3).max().shift())); s=pd.concat({'b':sw(B),'g':sw(G),'n':sw(N)},axis=1).reindex(x.index).dropna().astype(bool)
print('BARRIDA de maximo de 3 dias: BTC la hace el %.0f%% de los dias; cuando la hace el oro %.0f%%; cuando la hace Nasdaq %.0f%%'%(100*s.b.mean(),100*s.b[s.g].mean(),100*s.b[s.n].mean()))
