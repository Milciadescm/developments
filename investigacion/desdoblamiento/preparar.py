"""Teoria del desdoblamiento (3, 9, 27, 81, 243, 256) contra el precio, sola y con ICT. Hipotesis fijadas antes de ver resultados; cada una con su control."""
import sys; s=sys.argv[1]; src=open('/tmp/claude-0/s/006726243663/scratchpad/m2.py').read().split("if w=='sp':")[0]; sys.argv=['m2','none']; exec(src)
import pickle
x=m15(s); x=x[x.index>='2018-01-01']; O,H,L,C=(x[k].values for k in('Open','High','Low','Close')); n=len(x); T=x.index
tr=np.maximum(H[1:]-L[1:],np.maximum(abs(H[1:]-C[:-1]),abs(L[1:]-C[:-1]))); atr=pd.Series(np.r_[H[0]-L[0],tr]).ewm(alpha=1/96,adjust=False).mean().values
def zig(k):
    P=[]; d=1; ext=H[0]; ie=0
    for i in range(1,n):
        if d>0:
            if H[i]>ext: ext=H[i]; ie=i
            elif ext-L[i]>k*atr[i]: P.append((ie,ext,1,i)); d=-1; ext=L[i]; ie=i
        else:
            if L[i]<ext: ext=L[i]; ie=i
            elif H[i]-ext>k*atr[i]: P.append((ie,ext,-1,i)); d=1; ext=H[i]; ie=i
    return P
out=dict(s=s)
Z={k:zig(k) for k in(4,8)}
# A: cociente entre tramos seguidos  B: duracion en velas
out['r']={k:np.array([abs(np.log(p[i+2][1]/p[i+1][1])/np.log(p[i+1][1]/p[i][1])) for i in range(len(p)-2)]) for k,p in Z.items()}
out['b']={k:np.array([p[i+1][0]-p[i][0] for i in range(len(p)-1)]) for k,p in Z.items()}
# C: entrar en el retroceso r del tramo confirmado, stop en el origen, objetivo en el extremo
def niveles(k,rs):
    o=[]; p=Z[k]
    for a,b in zip(p[:-1],p[1:]):
        i0=b[3]+1; dr=b[2]; leg=abs(b[1]-a[1])
        for r in rs:
            e=b[1]-dr*r*leg; st=a[1]; tp=b[1]; risk=abs(e-st)
            if i0>=n or dr*(C[i0-1]-e)<=0 or risk<=0: continue
            pos=False; R=None
            for j in range(i0,min(i0+192,n)):
                lo=L[j] if dr>0 else H[j]; hi=H[j] if dr>0 else L[j]
                if not pos:
                    if dr*(lo-e)<=0:
                        pos=True
                        if dr*(lo-st)<=0: R=-1.; break
                        continue
                    if dr*(hi-tp)>0: break
                else:
                    if dr*(lo-st)<=0: R=-1.; break
                    if dr*(hi-tp)>=0: R=abs(tp-e)/risk; break
            if pos:
                if R is None: R=dr*(C[min(i0+191,n-1)]-e)/risk
                o.append((T[i0],r,R-e*C0[s]/risk))
    return pd.DataFrame(o,columns=['t','r','R'])
RS=[round(v,4) for v in np.arange(.2,.9,.02)]+[1/3,4/9,2/3,16/27,.5,.25,.75,8/9,.62,.705,.79]; out['niv']=niveles(4,RS)
# D: ICT = barrida del alto/bajo de ayer + FVG contrario; entrada en el FVG, stop en el extremo, objetivo 2R, cierre 16:00 NY
o=[]; G=[(d,g) for d,g in x.groupby(x.index.normalize()) if len(g)>=60]
for (d0,a),(d,g) in zip(G[:-1],G[1:]):
    ph,pl=a.High.max(),a.Low.min(); g=g[g.index.hour<16]; h,l,c=g.High.values,g.Low.values,g.Close.values; m=g.index
    for dr in(1,-1):
        sw=False; ex=None
        for q in range(2,len(g)-1):
            if m[q].hour<2: continue
            z=l[q]<pl if dr>0 else h[q]>ph
            if z: sw=True
            if not sw: continue
            v=l[q] if dr>0 else h[q]; ex=v if ex is None else (min(ex,v) if dr>0 else max(ex,v))
            gap=(l[q]>h[q-2]) if dr>0 else (h[q]<l[q-2])
            if not gap: continue
            e=l[q] if dr>0 else h[q]; risk=dr*(e-ex)
            if risk<=.1*atr[0]*0+e*C0[s]*3: continue
            R=None; pos=False
            for j in range(q+1,len(g)):
                lo=l[j] if dr>0 else h[j]; hi=h[j] if dr>0 else l[j]
                if not pos:
                    if dr*(lo-e)<=0:
                        pos=True; tj=m[j]
                        if dr*(lo-ex)<=0: R=-1.; break
                    continue
                if dr*(lo-ex)<=0: R=-1.; break
                if dr*(hi-e)>=2*risk: R=2.; break
            if pos:
                if R is None: R=dr*(c[-1]-e)/risk
                o.append((tj,m[q],dr,R-e*C0[s]/risk,(e-pl)/(ph-pl),q))
            break
out['ict']=pd.DataFrame(o,columns=['t','ts','dr','R','pos','q']); pickle.dump(out,open(f'/tmp/claude-0/s/006726243663/scratchpad/dob_{s}.pkl','wb')); print(s,len(x),{k:len(v) for k,v in Z.items()},len(out['niv']),len(o))
