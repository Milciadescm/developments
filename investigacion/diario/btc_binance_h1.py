import json,subprocess,concurrent.futures as F,pandas as pd,numpy as np
S='/tmp/claude-0/s/006726243663/scratchpad/'
def kl(iv,a,step,b):
    def g(t):
        for _ in range(4):
            r=subprocess.run(['curl','-s','-m','15',f'https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={iv}&startTime={t}&limit=1000'],capture_output=True).stdout
            try:
                x=json.loads(r)
                if isinstance(x,list): return x
            except Exception: pass
        print('fallo',t); return []
    with F.ThreadPoolExecutor(5) as p: R=[k for x in p.map(g,range(a,b,step*1000)) for k in x]
    d=pd.DataFrame([k[:5] for k in R],columns='t o h l c'.split()).astype(float).drop_duplicates('t').sort_values('t'); d.index=pd.to_datetime(d.t,unit='ms',utc=True); return d[['o','h','l','c']]
ms=lambda s:int(pd.Timestamp(s).timestamp()*1000)
d=kl('1h',ms('2017-08-17'),3600000,ms('2027-01-03')); d.to_pickle(S+'btc_h1.pkl'); print(len(d),d.index[0],d.index[-1],d.c.iloc[-1])
