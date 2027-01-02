import sys; sys.path.insert(0,'/tmp/claude-0/s/006726243663/scratchpad'); from btcfiel import *
import pickle
B=carga('data/largo/BTCUSDT_M15.csv'); B=B[B.index>='2017-12-01']
def viernes(z):  # cierre viernes 16:00 NY si la entrada fue antes
    return z
z=fiel(B,.0003); z=z[z.t>='2018-01-01']; ops=pickle.load(open(S+'/ops.pkl','rb')); pickle.dump(ops,open(S+'/ops_v3.pkl','wb')) if not os.path.exists(S+'/ops_v3.pkl') else None
ops=[o for o in ops if o[1]!='BTC']+[(t.t.tz_convert('UTC'),'BTC',t.R,t.r*.01,t.t.tz_convert('UTC')+pd.Timedelta(hours=24)) for t in z.itertuples()]; ops.sort(key=lambda o:o[4]); pickle.dump(ops,open(S+'/ops.pkl','wb')); A=pd.Timestamp('2022-11-01',tz='UTC')
s('BTC nov22+',z[z.t>=A]); q=z[z.t>=A].R
for r in(3,.25): e=1e5*(1+r/100*q).cumprod(); print(r,len(q),round(e.iloc[-1]),round(100*(1-e/e.cummax().clip(lower=1e5)).max(),1),'pips',round(100*q.mean()),'win',round(100*(q>0).mean()))
x=pd.read_pickle(S+'/oro_mt5.pkl')
for r in(.35,.5,1): e=1e4*(1+x.R*r/100).cumprod(); print('ORO MT5',r,round(e.iloc[-1]),'dd',round(100*(1-e/e.cummax().clip(lower=1e4)).max(),1))
