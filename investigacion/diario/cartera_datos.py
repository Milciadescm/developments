import sys,os; S='/tmp/claude-0/s/006726243663/scratchpad'; sys.path[:0]=[S+'/sim',S]; from d1 import *; os.chdir(S+'/sim'); import dia
CW=os.getcwd
def ea(*a,**k):
    os.chdir(S+'/sim'); return dia.ea(*a,**k)
def I(s): os.chdir('/home/user/developments'); return ic(s)
def Lg(s): os.chdir('/home/user/developments'); d=load_long(s); d.index=d.index.tz_localize(None); return d
X={}
for s in('US500',): d=I(s); X[s]=ea(d,d,1,3,s)
os.chdir(S+'/largo')
from fibfvg.largo import ampliar; ampliar("2018-01-01","2026-12-05")
from fibfvg import ultimate_real as U,retiros
from fibfvg.v2_eval import step
from fibfvg.config import SYMBOLS
o0=[o for o in U.todas() if o[1] in('BSLbtc','AMDoro')]
u=lambda x:pd.Timestamp(x,tz='UTC')
ops=[(o[0],{'BSLbtc':'BTC','AMDoro':'ORO'}[o[1]],o[2],o[3],o[0]+pd.Timedelta(hours=8 if o[1]=='AMDoro' else 24)) for o in o0]
for s,n in(('US500','US500'),):
    for t in X[s].itertuples(): ops.append((t.t.tz_localize('UTC'),n,t.R,t.stop*SYMBOLS[s].contract*.01,t.t.tz_localize('UTC')+pd.Timedelta(days=max(t.d,.5))))

z=pd.read_pickle(S+'/ses.pkl')
for t in z.itertuples(): q=t.t.tz_localize('America/New_York').tz_convert('UTC'); ops.append((q,'USTEC',t.R,(t.rk+2)*.01,q+pd.Timedelta(hours=3)))
ops.sort(key=lambda o:o[4]); A=u('2022-11-01'); Y=(u('2026-12-05')-A).days/365.25
import pickle; pickle.dump(ops,open(S+'/ops.pkl','wb'))
