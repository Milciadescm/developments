import sys,re,subprocess,os; S='/tmp/claude-0/s/006726243663/scratchpad'; sys.path.insert(0,S); sys.argv=['x']
from n2 import *
s=open('mql5/CC_Sesion.mq5').read(); os.chdir(S+'/sim')
f=re.search(r'^bool Evaluar\(.*?^\}\n',s,flags=re.S|re.M)[0].replace('MqlRates &r[]','MqlRates *r')
open('ses.cpp','w').write('''#include <cstdio>
#include <cfloat>
#include <cmath>
#include <vector>
#include <algorithm>
struct MqlRates{long time;double open,high,low,close;};
#define MathMax(a,b) std::max<double>(a,b)
#define MathMin(a,b) std::min<double>(a,b)
#define MathAbs fabs
double Mult=1.5,StopRango=.35;
'''+f+'''
int main(){std::vector<MqlRates>D;MqlRates a;while(scanf("%ld,%lf,%lf,%lf,%lf",&a.time,&a.open,&a.high,&a.low,&a.close)==5)D.push_back(a);
for(size_t i=3599;i<D.size();i++){int s;bool l,c;double k;if(Evaluar(&D[i-3599],3600,25200,s,l,c,k))printf("%zu,%d,%d,%d,%.5f\\n",i,s,l,c,k);}}''')
subprocess.run('g++ -O2 -w ses.cpp -o ses',shell=True,check=True); os.chdir('/home/user/developments')
x=m15('NAS100'); t=((x.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(seconds=1))+25200; z=x.copy(); z.insert(0,'t',t)
o=subprocess.run([S+'/sim/ses'],input=z.to_csv(header=False,index=False),capture_output=True,text=True).stdout
q=pd.read_csv(__import__('io').StringIO(o),names=['i','s','l','c','k']).set_index('i')
O,H,L,C=(x[k].values for k in('Open','High','Low','Close')); T=x.index; mi=T.hour*60+T.minute; day=T.normalize(); pos=None; R=[]; c=C0['NAS100']
for i in range(3600,len(x)-1):
    if not 570<=mi[i]<960: continue
    if pos and pos[4]!=day[i]: pos=None
    if pos:
        dr,e,t0,k,_=pos
        if dr*(L[i] if dr>0 else H[i])<=dr*e-k: R.append((t0,-1-e*c/k,dr,k,e)); pos=None; continue
        if mi[i]>=945: R.append((t0,(dr*(C[i]-e)-e*c)/k,dr,k,e)); pos=None; continue
    if i not in q.index: continue
    w=q.loc[i]
    if pos and (w.l if pos[0]>0 else w.c): R.append((pos[2],(pos[0]*(O[i+1]-pos[1])-pos[1]*c)/pos[3],pos[0],pos[3],pos[1])); pos=None
    if not pos and w.s: pos=(int(w.s),O[i+1],T[i+1],w.k,day[i])
ea=pd.DataFrame(R,columns=['t','R','dr','rk','e']); py=ruido(x,'NAS100'); py=py[py.t>=T[3600]]
m=ea.merge(py,on='t',how='outer',indicator=True); print(m._merge.value_counts().to_dict(),'dif R max',(m.R_x-m.R_y).abs().max()); print(m[m._merge!='both'][['t','R_x','R_y']].to_string()); pr('EA',ea); ea.to_pickle(S+'/ses.pkl')
