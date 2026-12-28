import pickle,pandas as pd,numpy as np; S='/tmp/claude-0/s/006726243663/scratchpad/'
p=pickle.load(open(S+'oro_mt5.pkl','rb')); print(type(p),getattr(p,'columns',None)); print(p.head(3) if hasattr(p,'head') else p[:3])
h=pd.read_csv('data/mt5/XAUUSD_H4.csv.gz',sep='\t'); h.index=pd.to_datetime(h['<DATE>']+' '+h['<TIME>']); O,C=h['<OPEN>'].values,h['<CLOSE>'].values; print(h.index[0],h.index[-1])
st=np.zeros(len(h)); cur=0; up=dn=None
for i in range(1,len(h)):
    if C[i]>O[i]:
        if C[i-1]<=O[i-1]: up=O[i]
        if dn is not None and C[i]>dn: cur=1
    elif C[i]<O[i]:
        if C[i-1]>=O[i-1]: dn=O[i]
        if up is not None and C[i]<up: cur=-1
    st[i]=cur
pickle.dump((h.index+pd.Timedelta(hours=4),st),open(S+'st4.pkl','wb'))
