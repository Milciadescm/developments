s=open('/tmp/claude-0/s/006726243663/scratchpad/x3.py').read().split('for w in(.35')[0]
s=s.replace("def cuenta(idx,w,dias=None):","def cuenta(idx,w0,dias=None,fr=None,wb=.3):").replace("    for j,k in enumerate(idx):\n","    for j,k in enumerate(idx):\n        w=wb if fr and pk-b>=fr*1000 else w0\n"); exec(s)
IX=[rng.integers(len(R),size=n5) for _ in range(4000)]
for n,w,fr,wb in(('.35',.35,None,0),('.45',.45,None,0),('.60',.6,None,0),('.60 freno 2%->.30',.6,2,.3),('.60 freno 2.5%->.30',.6,2.5,.3),('.60 freno 3%->.30',.6,3,.3),('.60 freno 2%->.20',.6,2,.2),('.60 freno 3%->.20',.6,3,.2)):
    h=cuenta(range(len(R)),w,D,fr,wb); y=[cuenta(np.where((D>=a)&(D<a+365))[0],w,D[(D>=a)&(D<a+365)],fr,wb) for a in range(0,365*6-30,30)]
    B=[cuenta(i,w,None,fr,wb) for i in IX]; Y1=[cuenta(i[:n1],w,None,fr,wb) for i in IX]; R0=R.copy(); R=R-R0.mean()/2; H=[cuenta(i,w,None,fr,wb)[0] for i in IX]; R=R0
    print(n,f'historia caida {h[1]:.1f} ret {h[2]:.0f}/{h[3]} | 12m {sum(z[2]>0 for z in y)}/{len(y)} media ${np.mean([z[2] for z in y]):.0f} | 5a quema {100*np.mean([z[0] for z in B]):.1f}% mediana {np.median([z[2] for z in B]):.0f} media {np.mean([z[2] for z in B]):.0f} | media ventaja {100*np.mean(H):.0f}% | 1a quema {100*np.mean([z[0] for z in Y1]):.1f}% sin retiro {100*np.mean([z[2]==0 for z in Y1]):.0f}%')
