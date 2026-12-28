# freno con el maximo del saldo cerrado, como lo calcula el bot (pct del maximo), y prueba de CaidaPct
import re,subprocess
s=open('/tmp/claude-0/s/006726243663/scratchpad/x3.py').read().split('for w in(.35')[0]
s=s.replace("def cuenta(idx,w,dias=None):","def cuenta(idx,w0,dias=None,fr=None,wb=.3):\n    cp=0.").replace("    for j,k in enumerate(idx):\n","    for j,k in enumerate(idx):\n        w=wb if fr and (cp-b)/(1e5+cp)*100>=fr else w0\n").replace("b+=r; pk=max(pk,b); bu","b+=r; pk=max(pk,b); cp=max(cp,b); bu").replace("b-=q/.8; pk","b-=q/.8; cp-=q/.8; pk"); exec(s)
IX=[rng.integers(len(R),size=n5) for _ in range(2500)]
for n,w,fr in(('.35',.35,None),('.60',.6,None),('.60 freno 3',.6,3)):
    h=cuenta(range(len(R)),w,D,fr); y=[cuenta(np.where((D>=a)&(D<a+365))[0],w,D[(D>=a)&(D<a+365)],fr) for a in range(0,365*6-30,30)]; B=[cuenta(i,w,None,fr) for i in IX]; R0=R.copy(); R=R-R0.mean()/2; H=[cuenta(i,w,None,fr)[0] for i in IX]; R=R0
    q=D>=1827; print(n,f'historia caida {h[1]:.1f} ret {h[2]:.0f}/{h[3]} | 12m {sum(z[2]>0 for z in y)}/{len(y)} media ${np.mean([z[2] for z in y]):.0f} | 5a quema {100*np.mean([z[0] for z in B]):.1f}% mediana {np.median([z[2] for z in B]):.0f} | media ventaja {100*np.mean(H):.0f}% | 2025-26 {np.prod(1+R[q]*w/100)*1e5:.0f}')
m=open('/home/user/developments/mql5/CC_M1_Asistente.mq5',encoding='utf-8-sig').read(); c=m[m.index('double CaidaPct'):m.index('// --- fin del freno')]; c=re.sub(r'const (\w+) &(\w+)\[\]',r'const \1 *\2',c)
open(S+'/cd.cpp','w').write('#include <cstdio>\ndouble MathMax(double a,double b){return a>b?a:b;}\n'+c+'''int main(){double v[]={100000,4000,-2000,-3000,3000,-1060};bool m[]={1,0,0,1,0,0};for(int n=1;n<=6;n++)printf("%.3f ",CaidaPct(v,m,n));}''')
subprocess.run(['g++','-o',S+'/cd',S+'/cd.cpp'],check=True); print('CaidaPct',subprocess.run([S+'/cd'],capture_output=True,text=True).stdout,'esperado 0 0 1.923 1.980 0 1.039')
