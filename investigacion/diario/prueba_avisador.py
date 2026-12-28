import re,subprocess,sys; S='/tmp/claude-0/s/006726243663/scratchpad/'; m=open('/home/user/developments/mql5/CC_Retiros.mq5').read()
inp='\n'.join(re.sub(r'^input ','',l).split('//')[0] for l in m.splitlines() if l.startswith('input'))
core=m[m.index('// --- calculo puro'):m.index('// --- fin del calculo')]; core=re.sub(r'const (\w+) &(\w+)\[\]',r'const \1 *\2',core)
open(S+'ret.cpp','w').write('''#include <cstdio>
#include <ctime>
#include <algorithm>
#include <vector>
typedef long datetime; struct MqlDateTime{int year,mon;}; double MathMax(double a,double b){return a>b?a:b;}
void TimeToStruct(datetime x,MqlDateTime&q){time_t z=x;tm*g=gmtime(&z);q.year=g->tm_year+1900;q.mon=g->tm_mon+1;}
'''+inp+core+'''
int main(int c,char**a){bool f=a[1][0]=='f';std::vector<long>t;std::vector<double>v;bool*mv=new bool[100000];int n=0;long x;double y;
 auto put=[&](long T,double V,bool M){t.push_back(T);v.push_back(V);mv[n++]=M;}; put(atol(a[2]),atof(a[3]),true); double b=atof(a[3]);
 while(scanf("%ld %lf",&x,&y)==2){ if(!f){double q=CalcReal(t.data(),v.data(),mv,n,x);if(q>0){put(x,-q,true);b-=q;printf("%ld %.2f\\n",x,q);} }
  if(y!=0){put(x,y,false);b+=y;} if(f){double q=CalcFondeo(t.data(),v.data(),mv,n,x+3600);if(q>0){put(x+3600,-q/NuestraParte,true);printf("%ld %.2f\\n",x,q);}}}
 fprintf(stderr,"saldo %.2f\\n",b);}''')
print(subprocess.run(['g++','-O1','-w','-o',S+'ret',S+'ret.cpp'],capture_output=True,text=True).stderr[:1500])
exec(open(S+'w3.py').read().split("for n,w in(('USTEC+oro+BTC'")[0])
S+='/'
for w in(T,dict(USTEC=.4,ORO=.45),dict(USTEC=.6)):
    d=serie(w); fu=retiros.una_cuenta(d,'colchon1000',cal[0]); r=subprocess.run([S+'ret','f',str(int(cal[0].timestamp())),'100000'],input='\n'.join(f'{int(f.timestamp())+72000} {p:.6f}' for f,p in d.items()),capture_output=True,text=True).stdout.split('\n')[:-1]
    c=[(str(pd.Timestamp(int(l.split()[0]),unit='s').date()),round(float(l.split()[1]))) for l in r]; print(w,'iguales',c==fu['pagos'],len(c),c[:3],fu['pagos'][:3])
rng=np.random.default_rng(1); x=[(int(f.timestamp())+72000,float(p)) for f,p in zip(cal,rng.normal(20,300,len(cal)))]; r=subprocess.run([S+'ret','r',str(int(cal[0].timestamp())),'10000'],input='\n'.join(f'{a} {b:.6f}' for a,b in x),capture_output=True,text=True); 
b=hi=1e4;mo=None;o=[]
for f,(a,p) in zip(cal,x):
    if mo is not None and (f.year,f.month)!=mo:
        if b>hi: q=.3*(b-hi); o.append(round(q,2)); b-=q; hi=b
    mo=(f.year,f.month); b+=p
c=[round(float(l.split()[1]),2) for l in r.stdout.split('\n')[:-1]]; print('real iguales',np.allclose(c,o,atol=.02) if len(c)==len(o) else (len(c),len(o)),len(o),r.stderr.strip(),round(b,2))
