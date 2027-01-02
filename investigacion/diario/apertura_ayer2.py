import sys; P=float(sys.argv[2]); exec(open('/tmp/claude-0/s/006726243663/scratchpad/pdo.py').read().split("if __name__")[0])
dc=np.array([c[f-1] for _,_,_,f in A]); D=pd.Series(dc); m20=D.rolling(20).mean().shift().values; ayer=D.shift().values
def run2(ancla,niv,conf,dias,rr,bias,modo,hmin=9.5):
    out=[]; libre=0
    for q,(pa,pb,i0,i1) in enumerate(A):
        if i0<700 or q<21: continue
        if bias and not ayer[q]<m20[q]: continue
        op=o[i0] if ancla=='hoy' else o[pa]; TP=np.floor(op/R0)*R0; pdh=h[pa:pb].max(); t0=None
        for i in range(max(i0+12,libre),i1-1):
            lv=pdh if niv=='PDH' else h[i0:i].max()
            if niv=='DIA' and not (hmin<=hr[i]<17): 
                continue
            if h[i]>lv and t0 is None: t0=i; n0=lv; top=h[i]
            if t0 is None: continue
            top=max(top,h[i])
            if i-t0>16: t0=None; continue
            if not (c[i]<n0 if conf=='cierre' else (c[i]<l[max(0,t0-4):t0+1].min() and c[i]<n0)): continue
            if not hmin<=hr[i]<17: t0=None; continue
            e=o[i+1]; st=(top+.25*at[i]) if modo=='maximo' else e+P*at[i]; rk=st-e; t0=None
            if rk<=2*C or (e-TP)/rk<rr: continue
            fi=min(A[min(q+dias,len(A)-1)][3],len(d))
            for k in range(i+1,fi):
                if h[k]>=st: r=-max(1,(o[k]-e)/-rk*-1) if (k>i+1 and o[k]>st) else -1; break
                if l[k]<=TP: r=(e-TP)/rk; break
            else: k=fi-1; r=(e-c[k])/rk
            out.append((d.index[i+1],r-C/rk,rk,(e-TP)/rk,e-TP,l[i+1:k+1].min()<=TP and r>0,q)); libre=k+1; break
    return pd.DataFrame(out,columns='t R rk rr dist tp dia'.split())
F=[]
for p in itertools.product(('hoy','ayer'),('PDH','DIA'),('cierre','mss'),(0,2,4),(1,2),(False,True)):
    z=run2(*p,modo='maximo' if P==0 else 'fijo'); r=res(z)
    if r: F.append(dict(ancla=p[0],niv=p[1],conf=p[2],dias=p[3],rrmin=p[4],bajista=p[5],**r))
F=pd.DataFrame(F); print(f'== {sym} stop','en el maximo' if P==0 else f'{P} ATR','variantes',len(F),'positivas',(F.R>0).sum(),'media',F.R.mean().round(3))
print(F.sort_values('t',ascending=False).head(5).to_string(index=False)); print(' mejor en 1a mitad'); print(F[F.n>=40].sort_values('h1',ascending=False).head(2).to_string(index=False,header=False))
