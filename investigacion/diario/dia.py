import re,subprocess,sys; sys.path.insert(0,'..')
from d1 import *
s=open('/home/user/developments/mql5/CC_Diario.mq5').read(); src=''
for n in('Media','ATR20','RSI2','Entrada','Salida'): src+=re.search(rf'^\w+ {n}\(.*?^\}}\n',s,flags=re.S|re.M)[0]
src=src.replace('MqlRates &r[]','MqlRates *r').replace('MqlRates &g[]','MqlRates *g')
open('dia.cpp','w').write('''#include <cstdio>
#include <cstdlib>
#include <cfloat>
#include <cmath>
#include <vector>
#include <algorithm>
struct MqlRates{double open,high,low,close;};
#define MathMax(a,b) std::max<double>(a,b)
#define MathMin(a,b) std::min<double>(a,b)
#define MathAbs fabs
bool RetrocesoRSI; double RSIMax=15; int RoturaDias=55,SalidaDias=20;
'''+src+'''
int main(int c,char**v){RetrocesoRSI=atoi(v[2]);FILE*f=fopen(v[1],"r");std::vector<MqlRates>D,G;MqlRates a,b;while(fscanf(f,"%lf,%lf,%lf,%lf,%lf,%lf,%lf,%lf",&a.open,&a.high,&a.low,&a.close,&b.open,&b.high,&b.low,&b.close)==8){D.push_back(a);G.push_back(b);}
for(size_t i=319;i<D.size();i++)printf("%zu,%d,%d,%.6f\\n",i,Entrada(&D[i-319],320,&G[i-319],320),Salida(&D[i-319],320),ATR20(&D[i-319],320));}''')
subprocess.run('g++ -O2 -w dia.cpp -o dia',shell=True,check=True)
def ea(d,g,rsi_,k,sym,h=None,ini=None):
    pd.concat([d[['Open','High','Low','Close']],g[['Open','High','Low','Close']]],axis=1).to_csv('d.csv',header=False,index=False)
    q=pd.read_csv(__import__('io').StringIO(subprocess.run(['./dia','d.csv',str(rsi_)],capture_output=True,text=True).stdout),names=['i','e','x','a']).set_index('i')
    O,H,L,C=(d[z].values for z in('Open','High','Low','Close')); T=d.index; pos=None; out=[]; eq=[]
    for i in range(320,len(d)):
        if ini and T[i]<pd.Timestamp(ini): continue
        if pos is None and q.e[i-1]: pos=[i,O[i],O[i]-k*q.a[i-1]]
        elif pos and q.x[i-1]: out.append((T[pos[0]],pos,O[i],T[i])); pos=None; continue
        if pos and L[i]<=pos[2]: out.append((T[pos[0]],pos,min(O[i],pos[2]) if i>pos[0] else pos[2],T[i])); pos=None
    R=[]
    for t,p,x,te in out: R.append((t,(x-p[1]-p[1]*COST[sym]-p[1]*SW*(te-t).days/365)/(p[1]-p[2]),(te-t).days,(p[1]-p[2])/p[1],x-p[1],p[1]-p[2]))
    return pd.DataFrame(R,columns=['t','R','d','s','mov','stop'])
if __name__=='__main__':
    PIP=dict(NAS100=.1,US500=.1,XAGUSD=.01); RK=dict(NAS100=3,US500=3,XAGUSD=1)
    for s_ in('NAS100','US500','XAGUSD'):
        d=ic(s_) if s_!='XAGUSD' else load_long(s_); g=d
        if s_=='XAGUSD':
            d.index=d.index.tz_localize(None); g=load_long('XAUUSD'); g.index=g.index.tz_localize(None); g=g.reindex(d.index).ffill().bfill()
        for ini in(None,'2020-01-01','2022-11-01'):
            x=ea(d,g,int(s_!='XAGUSD'),3 if s_!='XAGUSD' else 2,s_,ini=ini); r=RK[s_]/100; e=(1+r*x.R).cumprod()
            print(s_,ini,st(x),'| riesgo %d%%: $100K -> %d, dd %.1f%%, stop med %d pips'%(RK[s_],1e5*e.iloc[-1],100*(1-e/e.cummax().clip(lower=1)).max(),(x.stop/PIP[s_]).median()))
        if s_!='XAGUSD':
            p=test(d,s_,'rsi',(15,3)); x=ea(d,g,1,3,s_); p=p[p.t>=d.index[320]]; print('   mismas entradas que Python:',len(set(p.t)&set(x.t)),'python',len(p),'EA',len(x))
