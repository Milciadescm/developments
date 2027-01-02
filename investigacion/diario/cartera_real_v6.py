import pickle; S='/tmp/claude-0/s/006726243663/scratchpad'; a=[o for o in pickle.load(open(S+'/ops6.pkl','rb'))]+[o for o in pickle.load(open(S+'/ops4.pkl','rb')) if o[1]=='US500']; a.sort(key=lambda o:o[4]); pickle.dump(a,open(S+'/ops7.pkl','wb'))
g=open(S+'/sim/real4.py').read().replace('/ops4.pkl','/ops7.pkl').split('print({k')[0]; exec(g)
W=dict(USTEC=1.5,UDIA=1.5,ORO=1,BTC=3)
for n,e in(('USTEC oro BTC',{}),('+US500 1%+1%',dict(SPS=1,US500=1)),('+US500 .5%+.5%',dict(SPS=.5,US500=.5))):
    for i in(2500,): b,d,m,an=sim({**W,**e},i); print(n,i,round(b),'dd %.1f ops/a %.0f'%(100*d,m/Y),an)
