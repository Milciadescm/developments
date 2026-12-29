import pickle,sys,itertools,numpy as np,pandas as pd
S='/tmp/claude-0/s/006726243663/scratchpad'; esc=sys.argv[1]; u=lambda x:pd.Timestamp(x,tz='UTC'); A=u('2022-11-01'); ops=[o for o in pickle.load(open(S+'/ops7.pkl','rb')) if o[0]>=A]; ops.sort(key=lambda o:o[4]); Y=(u('2026-12-05')-A).days/365.25
BOT=dict(USTEC=dict(USTEC=1.5,UDIA=1.5),US500=dict(SPS=1,US500=1),ORO=dict(ORO=1),BTC=dict(BTC=3))
# unidad de mr: riesgo en $ de 0.01 lote a $1 por punto (indices), 0.01 BTC, 0.01 lote de oro
MULT={'mt5usuario':dict(I=1000,B=100,O=1),'uno':dict(I=100,B=1,O=1),'normal':dict(I=10,B=1,O=1)}[esc]
def mk(k): return MULT['B' if k=='BTC' else 'O' if k=='ORO' else 'I']
def sim(L,w,ini=2500,oromin=5000):
    b=pk=ini;dd=0;n=0;sk={};l=0
    for t,k,R,mr,x in L:
        f=w.get(k)
        if not f: continue
        if k=='ORO' and b<oromin: sk[k]=sk.get(k,0)+1; continue
        f/=100; q=mr*mk(k)
        if k=='BTC':
            if b<.8*pk: f=.0045
            elif l>=2: f/=2
        lots=np.floor(f*b/q+1e-9)
        if lots<1:
            if k=='BTC' and q<=.06*b: lots=1
            else: sk[k]=sk.get(k,0)+1; continue
        b+=lots*q*R; n+=1; pk=max(pk,b); dd=max(dd,1-b/pk)
        if k=='BTC': l=l+1 if R<0 else 0
    return b,dd,n,sk
if esc=='normal':
    for k in('USTEC','UDIA','SPS','US500','ORO','BTC'): v=np.array([o[3] for o in ops if o[1]==k]); print(k,'n',len(v),'riesgo $ unidad base mediana %.3f'%np.median(v),'2026 %.3f'%np.median([o[3] for o in ops if o[1]==k and o[0]>=u('2026-01-01')]))
M={}
for o in ops: M.setdefault((o[4].year,o[4].month),[]).append(o)
M=list(M.values()); rng=np.random.default_rng(5); IX=[rng.integers(len(M),size=12) for _ in range(1200)]
C=[c for r in range(1,5) for c in itertools.combinations(BOT,r)]
for c in C:
    for om in((5000,0) if 'ORO' in c else (5000,)):
        w={}; [w.update(BOT[z]) for z in c]; b,d,n,sk=sim(ops,w,2500,om); r5=sim([o for o in ops if o[0]>=u('2025-01-01')],w,2500,om)
        B=[sim([o for i in ix for o in M[i]],w,2500,om) for ix in IX]; e=np.array([z[0] for z in B]); 
        print('+'.join(c),'oro ya' if om==0 else '',f'final {b:.0f} caida {100*d:.1f}% n/a {n/Y:.0f} saltadas {sk} | 2025-26 {r5[0]:.0f} caida {100*r5[1]:.0f}% n {r5[2]} | 1 año: mediana {np.median(e):.0f} p10 {np.percentile(e,10):.0f} p90 {np.percentile(e,90):.0f} pierde {100*(e<2500).mean():.0f}% caida p95 {100*np.percentile([z[1] for z in B],95):.0f}%',flush=True)
