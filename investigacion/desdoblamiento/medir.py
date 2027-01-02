import pickle,numpy as np,pandas as pd
D={s:pickle.load(open(f'/tmp/claude-0/s/006726243663/scratchpad/dob_{s}.pkl','rb')) for s in('XAUUSD','XAGUSD','NAS100','US500','BTCUSD')}; rng=np.random.default_rng(369); SP=pd.Timestamp('2025-08-19')
fam=dict(desdobl=[1/27,1/9,2/9,1/3,4/9,16/27,2/3,8/9,243/256,256/243,9/8,1/8,1/4,1/2,3/4,3/2,2,3,9/4,4],ICT_fib=[.5,.62,.705,.79,1.27,1.62,2,.382,.236,2.62])
def exceso(v,pts,w,lo,hi):
    v=np.log(v[(v>0)]); pts=np.log([p for p in pts if lo<=p<=hi]); near=sum((abs(v-p)<w).sum() for p in pts); ref=sum(((abs(v-p)>=w)&(abs(v-p)<4*w)).sum() for p in pts)/3; return near/ref if ref else np.nan
for k in(4,8):
    v=np.concatenate([D[s]['r'][k] for s in D]); print('\nA cociente entre tramos, zigzag',k,'n',len(v))
    for f,p in fam.items():
        real=exceso(v,p,.012,.2,5); L=len([q for q in p if .2<=q<=5]); pl=[exceso(v,np.exp(rng.uniform(np.log(.2),np.log(5),L)),.012,.2,5) for _ in range(2000)]; print(f'  {f}: concentracion {real:.3f} (1 = nada especial) p {np.mean(np.array(pl)>=real):.2f} | por mercado',{s:round(exceso(D[s]["r"][k],p,.012,.2,5),2) for s in D})
    b=np.concatenate([D[s]['b'][k] for s in D]).astype(float); 
    for f,p in dict(tres=[9,27,81,243],dos=[8,16,32,64,128,256],doce=[13,12,108]).items():
        def ex(p,b=b): return sum((abs(b-q)<=max(.5,.02*q)).sum() for q in p)/sum(((abs(b-q)>max(.5,.02*q))&(abs(b-q)<=max(3.5,.08*q))).sum()*((2*np.floor(max(.5,.02*q))+1)/(2*(np.floor(max(3.5,.08*q))-np.floor(max(.5,.02*q))))) for q in p)
        real=ex(p); pl=[ex(np.round(np.exp(rng.uniform(np.log(8),np.log(260),len(p))))) for _ in range(2000)]; print(f'  B duracion {f} {p}: {real:.3f} p {np.mean(np.array(pl)>=real):.2f}')
N=pd.concat([D[s]['niv'].assign(s=s) for s in D]); g=N.groupby(N.r.round(4)).R.agg(['size','mean','std']); g['t']=g['mean']/g['std']*g['size']**.5
esp={round(q,4):q for q in(1/3,4/9,2/3,16/27,.25,.5,.75,8/9)}; ic=[.62,.705,.79]; grid=g[~g.index.isin(list(esp)+ic)]
print('\nC entrar en el retroceso, stop en el origen, objetivo el extremo'); fit=np.poly1d(np.polyfit(grid.index,grid['mean'],3)); sd=(grid['mean']-fit(grid.index)).std()
for nom,l in(('desdobl',sorted(esp)),('ICT OTE',ic)):
    for r in l: print(f'  {nom} {r}: n {g["size"][r]:.0f} {100*g["mean"][r]:+.1f} pips t {g["t"][r]:+.2f} | vecinos {100*fit(r):+.1f} z {(g["mean"][r]-fit(r))/sd:+.1f}')
print('  mejor nivel de la rejilla',grid['mean'].idxmax(),round(100*grid['mean'].max(),1),'rango',round(100*grid['mean'].min(),1))
I=pd.concat([D[s]['ict'].assign(s=s) for s in D]).reset_index(drop=True)
def st(z):
    r=z.R; return f"n {len(z)} {100*r.mean():+.1f} pips t {r.mean()/r.std()*len(z)**.5:+.2f} | antes {100*r[z.t<SP].mean():+.1f} despues {100*r[z.t>=SP].mean():+.1f}"
root=lambda k:np.where(k%9==0,9,k%9); dg=lambda t:t.dt.strftime('%H%M').map(lambda q:sum(map(int,q))); hora=root(dg(I.t)); fecha=root(I.t.dt.strftime('%d%m%Y').map(lambda q:sum(map(int,q)))); vela=root(I.q+1)
print('\nD ICT solo:',st(I)); [print('   ',s,st(z)) for s,z in I.groupby('s')]
pg=np.array([i/9 for i in range(-9,19)]); near=np.abs(I.pos.values[:,None]-pg).min(1)<1/54
F={'hora 3-6-9':np.isin(hora,(3,6,9)),'hora 1-4-7 (control)':np.isin(hora,(1,4,7)),'hora 2-5-8 (control)':np.isin(hora,(2,5,8)),'fecha 3-6-9':np.isin(fecha,(3,6,9)),'fecha 1-4-7 (control)':np.isin(fecha,(1,4,7)),'fecha 2-5-8 (control)':np.isin(fecha,(2,5,8)),'vela 3-6-9 del dia':np.isin(vela,(3,6,9)),'precio en novenos del rango de ayer':near,'hora y fecha 3-6-9':np.isin(hora,(3,6,9))&np.isin(fecha,(3,6,9))}
for f,m in F.items():
    r=I.R.values; pl=np.array([r[rng.permutation(len(r))[:m.sum()]].mean() for _ in range(3000)]); print(f'  + {f}:',st(I[m]),f'| azar mismo tamano p {(pl>=r[m].mean()).mean():.2f}')
    if '9' in f and 'control' not in f or 'noven' in f: print('        por mercado (pips)',{s:(int((m&(I.s==s)).sum()),round(100*r[m&(I.s==s).values].mean())) for s in D})
