PAX=False
import sys; exec(open('/tmp/claude-0/s/006726243663/scratchpad/pdo.py').read().split("if __name__")[0])
def bot(side,nivel,ret,stop,obj,dias,h1f):
    H,Lw=(h,l) if side<0 else (-l,-h); O,K=(o,c) if side<0 else (-o,-c); out=[]; lib=0
    for q,(pa,pb,i0,i1) in enumerate(A):
        if i0<700: continue
        x=hr[i0:i1]; w=i0+np.where((x>=9.5)&(x<11))[0]; pre=i0+np.where((x>=8.5)&(x<9.5))[0]
        if len(w)<5 or len(pre)<3: continue
        a,b=w[0],w[-1]; am=H[a:b+1].max(); niv={'pre':H[pre].max(),'dia':H[i0:a].max(),'PDH':H[pa:pb].max()}[nivel]
        if not (am>niv and K[b]<niv): continue                     # barrida fallida dentro de 9:30-11:00
        fig=lambda z:(np.floor(z/R0)*R0 if side<0 else -np.ceil(z/R0)*R0)
        lo=Lw[a+int(np.argmax(H[a:b+1])):b+1].min(); TP={'hoy':fig(o[i0]),'ayer':fig(o[pa]),'amlow':Lw[a:b+1].min(),'2R':None}[obj]
        for i in range(max(b+1,lib),i1-1):
            if hr[i]>=16 or hr[i]<11: break
            if H[i]>=am: break                                      # supera el maximo de NYAM: idea anulada
            e_=lo+ret*(am-lo)                                       # limitada en el rebote
            if hr[i]<h1f: lo=min(lo,Lw[i]); continue
            if H[i]<e_: lo=min(lo,Lw[i]); continue
            e_=max(e_,O[i]); rk=(am+.25*at[i]-e_) if stop=='am' else float(stop)*at[i]; st=e_+rk; tp=e_-2*rk if TP is None else TP
            if rk<=2*C or (e_-tp)/rk<1: break
            fi=min(A[min(q+dias,len(A)-1)][3],len(d))
            if H[i]>=st: R=-1; k=i
            else:
                for k in range(i+1,fi):
                    if H[k]>=st: R=-max(1,(O[k]-e_)/rk); break
                    if Lw[k]<=tp: R=(e_-tp)/rk; break
                else: k=fi-1; R=(e_-K[k])/rk
            out.append((d.index[i],R-C/rk,rk,(e_-tp)/rk,e_-tp,R>0 and Lw[i+1:k+1].min()<=tp,q)); lib=k+1; break
    return pd.DataFrame(out,columns='t R rk rr dist tp dia'.split())

W1=11.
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

# tendencia en 4 horas con giros confirmados (2 velas a cada lado), sin mirar el futuro
Q=d.resample('4h',offset='1h').agg({'High':'max','Low':'min','Close':'last'}).dropna(); qh,ql=Q.High.values,Q.Low.values; te=Q.index+pd.Timedelta(hours=4)
sh=[];sl=[];est=[]
for i in range(len(Q)):
    j=i-2
    if j>=2:
        if qh[j]==qh[j-2:j+3].max(): sh.append(qh[j])
        if ql[j]==ql[j-2:j+3].min(): sl.append(ql[j])
    est.append(0 if len(sh)<2 or len(sl)<2 else -1 if sh[-1]<sh[-2] and sl[-1]<sl[-2] else 1 if sh[-1]>sh[-2] and sl[-1]>sl[-2] else 0)
est=np.array(est); te=te.values
dcl=pd.Series([c[f-1] for _,_,_,f in A]); m20=dcl.rolling(20).mean().shift().values; ay=dcl.shift().values
def anota(z,sd=-1):
    k=np.searchsorted(te,z.t.values,side='right')-1; z=z.copy(); z['h4']=est[k]; z['d20']=np.where(ay[z.dia]<m20[z.dia],-1,1); return z
def pr(n,z):
    m=res(z) if len(z)>=8 else None
    if len(z)>=8: g=z.R; print(f'  {n:34s} n {len(z):3d} gana {100*(g>0).mean():.0f}% R {g.mean():+.3f} t {g.mean()/g.std()*len(g)**.5:+.2f} | 1a {g[z.t<T].mean():+.2f} 2a {g[z.t>=T].mean():+.2f} | stop {z.rk.median()/PIP:.0f} pips')
    else: print('  ',n,'solo',len(z))
def modeloA(SD=-1,stop=4,obj='fondo2',modo='tres'):
    S_,M=prep(SD); out=[]; lib=0
    for q,mo,i,e,top,V,_ in S_:
        if mo!=modo or not V or i<lib: continue
        st=e+stop*at[i]; tp={'fondo2':V[min(1,len(V)-1)][1],'cerca':V[0][0],'fondo':V[0][1]}[obj]; rk=st-e
        if rk<=2*C or (e-tp)/rk<1: continue
        R,k,ok=sale(M,i,q,e,st,tp,0); out.append((d.index[i+1],R-C/rk,rk,(e-tp)/rk,e-tp,ok,q)); lib=k+1
    return pd.DataFrame(out,columns='t R rk rr dist tp dia'.split())

for n,sd in (('VENTA',-1),('COMPRA',1)):
    for nn,z in (('B 79% -> apertura ayer',bot(sd,'pre',.79,'am','ayer',0,11)),('B 79% -> 2R',bot(sd,'pre',.79,'am','2R',0,11)),('A 3 dias -> 2o FVG',modeloA(sd))):
        print(sym,n,nn); z=anota(z); pr('todas',z)
        if not PAX: pr('4h a favor',z[z.h4==sd]); pr('4h en contra',z[z.h4==-sd])
        if PAX: pr('NUEVO: antes de nov 2022',z[z.t<'2022-11-01']); pr('mismo periodo que IC',z[z.t>='2022-11-01'])
