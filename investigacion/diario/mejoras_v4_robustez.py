import sys; W=sys.argv[1]; src=open('/tmp/claude-0/s/006726243663/scratchpad/m2.py').read().split("if w=='sp':")[0]; sys.argv=['m2','none']; exec(src); w=W
def det(n,q):
    pr(n,q); print('   desde 2020: ',st(q[q.t>='2020-01-01'])); k=np.sort(q.R)[::-1]; print('   sin la mejor %.3f, sin 3 mejores %.3f, max %.1f'%(k[1:].mean(),k[3:].mean(),k[0]))
if w=='idx':
    for s in('US500','NAS100'):
        b=d1(s); I=ind(b); c=b.Close; up=c>I['m200']; m5=c>I['m5']; ma=c>b.High.shift()
        det(s+' ACTUAL rsi15 m5 s3',corre(b,I['atr'],(I['rsi']<15)&up,m5,3,C0[s]))
        for r in(20,25,30):
            for ib in(.2,.3,.4):
                for nn,x in(('m5',m5),('maxayer',ma)):
                    q=corre(b,I['atr'],(I['rsi']<r)&(I['ibs']<ib)&up,x,2,C0[s]); (det if r==25 and ib==.3 else pr)(f'{s} rsi{r}&ibs{ib} {nn} s2',q)
        q=corre(b,I['atr'],(I['rsi']<25)&(I['ibs']<.3)&up,ma if s=='US500' else m5,2,C0[s]*3); pr('  coste x3',q)
        # control: dias al azar sobre la media 200
        rng=np.random.default_rng(1); v=[]
        base=corre(b,I['atr'],(I['rsi']<25)&(I['ibs']<.3)&up,ma if s=='US500' else m5,2,C0[s]); p=.12
        for _ in range(150): sg=pd.Series(rng.random(len(b))<p,index=b.index)&up; v.append(corre(b,I['atr'],sg,ma if s=='US500' else m5,2,C0[s]).R.mean())
        print('  azar media %.3f p=%.3f'%(np.mean(v),np.mean(np.array(v)>=base.R.mean())))
if w=='plata':
    b=d1('XAGUSD'); b=b[b.index>='2004-01-01']; I=ind(b); c=b.Close; g=d1('XAUUSD'); gc=g.Close.reindex(b.index,method='ffill'); gu=gc>gc.rolling(200).mean(); cc=C0['XAGUSD']; up=c>I['m200']
    det('ACTUAL rot55 sale bajo20 oro200',corre(b,I['atr'],(c>b.High.shift().rolling(55).max())&gu,c<b.Low.shift().rolling(20).min(),2,cc))
    for n in(10,20,40,60,100):
        for tr in(2,2.5,3,3.5): 
            for k in(2,3): q=corre(b,I['atr'],(c>b.High.shift().rolling(n).max())&gu,c<0,k,cc,trail=tr); (det if n==100 and tr==3 and k==3 else pr)(f'rot{n} trail{tr} stop{k}',q)
    hv=(c.pct_change().rolling(20).std()<c.pct_change().rolling(250).std())
    for n in(20,55,100): pr(f'rot{n} trail3 calma',corre(b,I['atr'],(c>b.High.shift().rolling(n).max())&gu&hv,c<0,3,cc,trail=3))
    rat=gc/c
    for n in(20,60): pr(f'rot20 trail3 plata lidera {n}d',corre(b,I['atr'],(c>b.High.shift().rolling(20).max())&gu&(rat<rat.shift(n)),c<0,3,cc,trail=3))
if w=='intra':
    # plata: ventanas de sesion con direccion del oro (rotura del rango del oro -> entra en plata)
    a=m15('XAGUSD'); g=m15('XAUUSD'); j=a.join(g,rsuffix='g',how='inner'); D=[(d,z) for d,z in j.groupby(j.index.normalize()) if len(z)>50]
    dc=pd.Series({d:z.Closeg.iloc[-1] for d,z in D}); sm=dc.rolling(20).mean().shift(); pc=dc.shift()
    for r0,r1,fin in((0,3*60,12*60),(3*60,8*60,16*60),(8*60,9*60+30,16*60),(9*60+30,10*60,16*60)):
        for conf in('oro','ambos'):
            for f in(0,1):
                o=[]
                for d,z in D:
                    m=z.index.hour*60+z.index.minute; R=z[(m>=r0)&(m<r1)]; T=z[(m>=r1)&(m<fin)]
                    if len(R)<2 or len(T)<6: continue
                    hg,lg,hs,ls=R.Highg.max(),R.Lowg.min(),R.High.max(),R.Low.min(); C=T.Closeg.values; c=T.Close.values; O,H,L=(T[k].values for k in('Open','High','Low'))
                    q=next((q for q in range(len(T)-3) if (C[q]>hg or C[q]<lg) and (conf=='oro' or (C[q]>hg and c[q]>hs) or (C[q]<lg and c[q]<ls))),None)
                    if q is None: continue
                    dr=1 if C[q]>hg else -1
                    if f and not dr*(pc[d]-sm[d])>0: continue
                    e=O[q+1]; sl=(hs+ls)/2; r=dr*(e-sl)
                    if r<.003*e: r=.003*e; sl=e-dr*r
                    X=None
                    for i in range(q+1,len(T)):
                        if dr*((L[i] if dr>0 else H[i])-sl)<=0: X=-1; break
                        if dr*((H[i] if dr>0 else L[i])-e)>=2*r: X=2; break
                    if X is None: X=dr*(c[-1]-e)/r
                    o.append((T.index[q+1],X-e*C0['XAGUSD']/r))
                pr(f'plata/oro rango {r0//60}-{r1/60:.1f}h hasta {fin//60} {conf} tend{f}',pd.DataFrame(o,columns=['t','R']))
