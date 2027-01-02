import sys; exec(open('/tmp/claude-0/s/006726243663/scratchpad/pdo.py').read().split("if __name__")[0])
dd=d.index.normalize(); T0=T
rows=[]
for q,(pa,pb,i0,i1) in enumerate(A):
    if q+1>=len(A): break
    x=hr[i0:i1]; w=np.where((x>=8.5)&(x<10.75))[0]; 
    if len(w)<9: continue
    a,b=i0+w[0],i0+w[-1]; ph,pl=h[i0:a].max(),l[i0:a].min(); H,L=h[a:b+1].max(),l[a:b+1].min(); cc=c[b]; rg=np.mean([h[u0:u1].max()-l[u0:u1].min() for u0,u1,_,_ in A[max(0,q-14):q+1]])
    n0,n1=A[q+1][2],A[q+1][3]; mv=(cc-o[a])/rg; ta=H>ph; tb=L<pl
    tipo='barre max y vuelve' if ta and not tb and cc<ph else 'barre min y vuelve' if tb and not ta and cc>pl else 'rompe max y sigue' if ta and not tb else 'rompe min y sigue' if tb and not ta else 'otro'
    rows.append((d.index[a],mv,(c[i1-1]-cc)/rg,(c[n1-1]-c[i1-1])/rg,(c[n1-1]-cc)/rg,tipo,h[i0:i1].max()==max(H,ph) and H>=ph,H==h[i0:i1].max(),L==l[i0:i1].min()))
r=pd.DataFrame(rows,columns='t mv resto man dos tipo x maxdia mindia'.split()); s=np.sign(r.mv)
print('##',sym,'dias',len(r),'| el max o el min del dia cae en la ventana: %.0f%%'%(100*(r.maxdia|r.mindia).mean()))
def e(v): return f'{v.mean():+.3f} t{v.mean()/v.std()*len(v)**.5:+.1f} acierto {100*(v>0).mean():.0f}%'
print(' seguir la direccion de la ventana -> resto del dia',e(s*r.resto),'| dia siguiente',e(s*r.man)); g=r[r.mv.abs()>.3]; k=np.sign(g.mv); print(' solo ventana fuerte n',len(g),'resto',e(k*g.resto),'| siguiente',e(k*g.man))
for n,g in r.groupby('tipo'): print(f'  {n:20s} n {len(g):4d} resto {e(g.resto)} | siguiente {e(g.man)}')
# modelo: barrida del extremo de NYAM despues de la ventana y regreso
F=[]
def bot(side,w0,w1,conf,hasta,obj,dias,stop,filtro):
    H,Lw=(h,l) if side<0 else (-l,-h); O,K=(o,c) if side<0 else (-o,-c); out=[]; lib=0
    for q,(pa,pb,i0,i1) in enumerate(A):
        if i0<700: continue
        x=hr[i0:i1]; w=np.where((x>=w0)&(x<w1))[0]
        if len(w)<5: continue
        a,b=i0+w[0],i0+w[-1]; am=H[a:b+1].max(); al=Lw[a:b+1].min(); op=o[i0]; opa=o[pa]
        fig=lambda z:(np.floor(z/R0)*R0 if side<0 else -np.ceil(z/R0)*R0)
        TP=fig(op) if obj=='hoy' else fig(opa) if obj=='ayer' else al if obj=='amlow' else None
        if filtro=='contra' and not K[b]<O[a]: continue
        if filtro=='favor' and not K[b]>O[a]: continue
        t0=None
        for i in range(max(b+1,lib),i1-1):
            if hr[i]>=hasta or hr[i]<w1: break
            if H[i]>am and t0 is None: t0=i; top=H[i]
            if t0 is None: continue
            top=max(top,H[i])
            if i-t0>8: break
            if not (K[i]<am if conf=='cierre' else (K[i]<am and K[i]<Lw[t0-3:t0].min())): continue
            e_=O[i+1]; rk=(top+.25*at[i] if stop=='max' else e_+float(stop)*at[i])-e_; st=e_+rk
            tp=e_-2*rk if TP is None else TP
            if rk<=2*C or (e_-tp)/rk<1: break
            fi=min(A[min(q+dias,len(A)-1)][3],len(d))
            for k in range(i+1,fi):
                if H[k]>=st: R=-1 if k==i+1 or O[k]<=st else -(O[k]-e_)/rk; break
                if Lw[k]<=tp: R=(e_-tp)/rk; break
            else: k=fi-1; R=(e_-K[k])/rk
            out.append((d.index[i+1],R-C/rk,rk,(e_-tp)/rk,e_-tp,R>0 and Lw[i+1:k+1].min()<=tp,q)); lib=k+1; break
    return pd.DataFrame(out,columns='t R rk rr dist tp dia'.split())
for sd in(-1,1):
    for p in itertools.product(((8.5,10.75),(9.5,11)),('cierre','mss'),(14.5,16),('hoy','ayer','amlow','2R'),(0,2),('max','2'),('','contra','favor')):
        z=bot(sd,*p[0],*p[1:]); m=res(z)
        if m: F.append(dict(lado='venta' if sd<0 else 'compra',v=p[0][0],conf=p[1],hasta=p[2],obj=p[3],dias=p[4],stop_=p[5],filtro=p[6],**m))
F=pd.DataFrame(F); F.to_pickle(f'/tmp/claude-0/s/006726243663/scratchpad/am_{sym}.pkl')
for sd,g in F.groupby('lado'): print(sd,'variantes',len(g),'positivas',(g.R>0).sum(),'media',g.R.mean().round(3),'| ambas mitades + y t>=2:',((g.h1>0)&(g.h2>0)&(g.t>=2)).sum()); print(g.sort_values('t',ascending=False).head(4).to_string(index=False)); print(g[g.n>=40].sort_values('h1',ascending=False).head(2).to_string(index=False,header=False))
