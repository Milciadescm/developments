import pandas as pd,numpy as np
S='/tmp/claude-0/s/006726243663/scratchpad/'; d=pd.read_pickle(S+'btc_h1.pkl'); print(d.tail(36).iloc[::1][['h','l','c']].round(0).T.to_string() if 0 else '', 'ultimo',d.index[-1],d.c.iloc[-1])
Q=d.resample('4h').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna(); print(Q.tail(22).round(0).to_string())
for i in range(len(Q)-70,len(Q)):
    for s,z in((-1,(Q.h.iloc[i],Q.l.iloc[i-2])),(1,(Q.h.iloc[i-2],Q.l.iloc[i]))):
        if z[1]-z[0]>100:
            R=Q.iloc[i+1:]; near,far=(z[0],z[1]) if s<0 else (z[1],z[0]); t=R[(R.h>=near) if s<0 else (R.l<=near)]; u=R[(R.h>=far) if s<0 else (R.l<=far)]
            print('FVG','bajista' if s<0 else 'alcista',Q.index[i-1],round(z[0]),'-',round(z[1]),'tocado',t.index[0] if len(t) else 'no','atravesado',u.index[0] if len(u) else 'no')
o,h,l,c=(d[q].values for q in 'ohlc'); n=len(d); P=c[-1]; D=d.resample('1D').c.last(); ma=D.rolling(200).mean().shift().reindex(d.index,method='ffill').values
H4,L4,C4=Q.h.values,Q.l.values,Q.c.values; pos=np.searchsorted(d.index.values,Q.index.values); lo=pd.Series(L4).rolling(18).min().shift().values
up,dn,sl,f1,f2=50301.49/P-1,1-43000/P,1-45990.1/P,47406/P-1,48950/P-1
ev=[];last=-99
for i in range(1300,len(Q)-1):
    if i-last<12 or not any(C4[j]<lo[j] for j in range(i-5,i+1)): continue
    for j in range(i,i-6,-1):
        if H4[j]<L4[j-2] and (j==i or H4[j+1:i+1].max()<H4[j]) and C4[i]<H4[j]: ev.append((i,H4[j],L4[j-2])); last=i; break
def race(k,a,b,m=14*24):
    for j in range(k,min(n,k+m)):
        x,y=l[j]<=b,h[j]>=a
        if x: return -1,j
        if y: return 1,j
    return 0,None
def show(nm,E):
    k=[(pos[i]+4,C4[i],z0,z1) for i,z0,z1 in E if pos[i]+4+336<n]; g=lambda v:f'{100*np.mean(v):.0f}%'
    a=[race(j,e*(1+up),e*(1-dn))[0] for j,e,_,_ in k]; b=[race(j,e*(1+f1),e*(1-sl))[0] for j,e,_,_ in k]
    print(nm,'n',len(k),'| 50,301 antes que 43,000:',g([x==1 for x in a]),'43,000 antes:',g([x==-1 for x in a]),'ninguno',g([x==0 for x in a]))
    w=[];v=[]
    for j,e,z0,z1 in k:
        r,t=race(j,e*(1+f1),e*(1-dn)); 
        if r==1: q=race(t+1,e*(1+up),e*(1-dn)); w.append(q[0]); v.append(race(t+1,e*(1+f2),e*(1-sl))[0])
    print('   toca primero +%.1f%% (zona 47,406): %s; despues 50,301 antes %s, 43,000 antes %s'%(100*f1,g([race(j,e*(1+f1),e*(1-dn))[0]==1 for j,e,_,_ in k]),g([x==1 for x in w]),g([x==-1 for x in w])))
    q=[race(j,e*(1+up),e*(1-sl)) for j,e,_,_ in k]; m=[(j,e) for (j,e,_,_),(r,t) in zip(k,q) if r==-1]; print('   stop 45,990 tocado antes que el objetivo',g([r==-1 for r,_ in q]),'| de los parados, cuantos llegan luego a 50,301 sin pasar por 43,000',g([race(j,e*(1+up),e*(1-dn))[0]==1 for j,e in m]))
show('todos',ev); show('bajo media 200',[x for x in ev if C4[x[0]]<ma[pos[x[0]]]]); show('desde 2022',[x for x in ev if Q.index[x[0]]>=pd.Timestamp('2022',tz='UTC')])
