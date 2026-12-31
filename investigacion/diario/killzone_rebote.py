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
F=[]
for sd in(-1,1):
    for p in itertools.product(('pre','dia','PDH'),(.5,.62,.79),('am','1','2'),('hoy','ayer','amlow','2R'),(0,2,4),(11,13)):
        z=bot(sd,*p); m=res(z)
        if m: F.append(dict(lado='venta' if sd<0 else 'compra',niv=p[0],ret=p[1],stop_=p[2],obj=p[3],dias=p[4],desde=p[5],**m))
F=pd.DataFrame(F); print('##',sym)
for sd,g in F.groupby('lado'): print(sd,'variantes',len(g),'positivas',(g.R>0).sum(),'media',g.R.mean().round(3),'| pasan 3:',((g.h1>0)&(g.h2>0)&(g.t>=2)).sum()); print(g.sort_values('t',ascending=False).head(3).to_string(index=False))
z=[ (np.floor(0)) ]
r=[]
for q,(pa,pb,i0,i1) in enumerate(A[:-1]):
    rg=h[i0:i1].max()-l[i0:i1].min(); n1=A[q+1][3]; r.append((c[n1-1]-c[i1-1])/rg)
r=np.array(r); print('base: dia siguiente sube %.0f%% de las veces'%(100*(r>0).mean()))
F=pd.read_pickle(f'/tmp/claude-0/s/006726243663/scratchpad/am_{sym}.pkl'); g=F[(F.lado=='venta')&(F.conf=='mss')&(F.obj=='amlow')&(F.stop_=='2')&(F.filtro=='')]; print(g.to_string(index=False))
