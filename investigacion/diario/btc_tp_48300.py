import pandas as pd,numpy as np
S='/tmp/claude-0/s/006726243663/scratchpad/'; d=pd.read_pickle(S+'btc_h1.pkl'); print(d.tail(36).iloc[::1][['h','l','c']].round(0).T.to_string() if 0 else '', 'ultimo',d.index[-1],d.c.iloc[-1])
Q=d.resample('4h').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna(); 0 and print(Q.tail(22).round(0).to_string())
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

E=46852.69;SL=45990.10;print('ahora',P,'max/min desde la entrada aprox',d['2027-01-02 07:00':].h.max(),d['2027-01-02 07:00':].l.min())
for T in(48300,50301.49):
    print('TP',T,'pips',round(T-E),'RR %.2f'%((T-E)/(E-SL)),'equilibrio %.0f%%'%(100*(E-SL+6.4)/(T-SL)))
    for nm,ref in(('desde la entrada',E),('desde el precio actual',P)):
        for g,ev_ in(('todos',ev),('bajo media200',[x for x in ev if C4[x[0]]<ma[pos[x[0]]]]),('2022+',[x for x in ev if Q.index[x[0]]>=pd.Timestamp('2022',tz='UTC')])):
            r=np.array([race(pos[i]+4,C4[i]*T/ref,C4[i]*SL/ref)[0] for i,_,_ in ev_ if pos[i]+4+336<n]); print('  ',nm,g,len(r),'TP %.0f%% SL %.0f%%'%(100*(r==1).mean(),100*(r==-1).mean()))
