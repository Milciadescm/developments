import sys; exec(open('/tmp/claude-0/s/006726243663/scratchpad/pdo.py').read().split("if __name__")[0])
W1=float(sys.argv[2])                       # fin de la ventana
H1=d.resample('1h').agg({'Open':'first','High':'max','Low':'min','Close':'last'}).dropna(); hh,hl=H1.High.values,H1.Low.values; pos=np.searchsorted(d.index.values,H1.index.values)
nx=np.r_[pos[1:],len(d)]
def zonas(sd):                              # FVG de H1 a favor del precio (abajo para vender): (borde cercano, borde lejano, indice M15 en que queda formado, indice en que se toca/llena)
    a,b=(hh,hl) if sd<0 else (-hl,-hh); Lm=l if sd<0 else -h; Z=[]
    for i in range(2,len(H1)):
        if b[i]>a[i-2] and (H1.index[i]-H1.index[i-2]).total_seconds()<=3*3600: Z.append((b[i],a[i-2],nx[i]))
    return Z
def lista(sd): return zonas(sd)
def prep(sd):
    Z=lista(sd); H,Lw,O,K=(h,l,o,c) if sd<0 else (-l,-h,-o,-c); f=[z[2] for z in Z]; S_=[]
    for q,(pa,pb,i0,i1) in enumerate(A):
        if q<5 or i0<700: continue
        x=hr[i0:i1]; w=i0+np.where((x>=8.5)&(x<W1))[0]
        if len(w)<5: continue
        prev=[H[A[q-j][0]:A[q-j][1]].max() for j in(0,1,2)]; a,b=w[0],w[-1]
        for modo in('uno','tres'):
            t0=None; done=False
            for i in range(a,i1-1):
                if hr[i]>=16: break
                if t0 is None:
                    if i>b: break
                    ya=H[i0:i].max(); L=[p for p in prev if ya<=p<H[i]] if modo=='uno' else ([max(prev)] if ya<=max(prev)<H[i] else [])
                    if L: t0=i; n0=max(L); top=H[i]
                if t0 is None: continue
                top=max(top,H[i])
                if i-t0>8: t0=None; continue
                if K[i]<n0:
                    e=O[i+1]; j0=np.searchsorted(f,i-96*5); j1=np.searchsorted(f,i,side='right'); V=[]
                    for z in Z[j0:j1]:
                        m=Lw[z[2]:i+1].min() if z[2]<=i else 1e18
                        near=min(z[0],m)
                        if near>z[1] and near<e: V.append((near,z[1]))
                    V.sort(reverse=True); S_.append((q,modo,i,e,top,V,-1)); break
    return S_,(H,Lw,O,K)
def sale(M,i,q,e,st,tp,dias):
    H,Lw,O,K=M; fi=min(A[min(q+dias,len(A)-1)][3],len(d)); rk=st-e
    for k in range(i+1,fi):
        if H[k]>=st: return (-1 if k==i+1 else -max(1,(O[k]-e)/rk)),k,False
        if Lw[k]<=tp: return (e-tp)/rk,k,True
    return (e-K[fi-1])/rk,fi-1,False
F=[]
for sd in(-1,1):
    S_,M=prep(sd); lado='venta' if sd<0 else 'compra'
    for modo in('uno','tres'):
        X=[s for s in S_ if s[1]==modo and s[5]]; g=[]
        for q,_,i,e,top,V,_2 in X:                                            # prueba justa: FVG frente a la misma distancia al otro lado
            D_=e-V[0][0]
            if D_<.5*at[i]: continue
            r,k,ok=sale(M,i,q,e,e+D_,V[0][0],4); g.append(1 if ok else 0 if r<=-1 else .5)
        g=np.array(g); 
        if len(g)>9: print(f'{sym} {lado} {modo}: barridas {len([s for s in S_ if s[1]==modo])}, con FVG {len(g)}; toca el FVG antes que la misma distancia en contra {100*(g==1).mean():.0f}% contra {100*(g==0).mean():.0f}%  z {(((g==1).sum()-(g==0).sum())/max(1,((g!=.5).sum())**.5)):+.1f}')
        for stop,obj,dias,rr in itertools.product(('max','1','2','4'),('cerca','medio','fondo','ultimo','fondo2'),(0,2,4),(1,2)):
            out=[]; lib=0
            for q,_,i,e,top,V,_2 in X:
                if i<lib: continue
                st=top+.25*at[i] if stop=='max' else e+float(stop)*at[i]; v=V[0]; tp={'cerca':v[0],'medio':(v[0]+v[1])/2,'fondo':v[1],'ultimo':V[-1][1],'fondo2':V[min(1,len(V)-1)][1]}[obj]; rk=st-e
                if rk<=2*C or (e-tp)/rk<rr: continue
                R,k,ok=sale(M,i,q,e,st,tp,dias); out.append((d.index[i+1],R-C/rk,rk,(e-tp)/rk,e-tp,ok,q)); lib=k+1
            z=pd.DataFrame(out,columns='t R rk rr dist tp dia'.split()); m=res(z)
            if m: F.append(dict(lado=lado,barre=modo,stop_=stop,obj=obj,dias=dias,rrmin=rr,**m))
F=pd.DataFrame(F)
if len(F):
    for sd,g in F.groupby('lado'): print(sym,sd,'hasta',W1,'variantes',len(g),'positivas',(g.R>0).sum(),'media',g.R.mean().round(3),'| t>=2 y ambas mitades:',((g.h1>0)&(g.h2>0)&(g.t>=2)).sum()); print(g.sort_values('t',ascending=False).head(4).to_string(index=False))
