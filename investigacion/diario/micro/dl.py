import sys,lzma,struct,datetime as D,concurrent.futures as F,subprocess,os,numpy as np
S='/tmp/claude-0/s/006726243663/scratchpad/tk/'
def get(sym,d,h):
    u=f'https://datafeed.dukascopy.com/datafeed/{sym}/{d.year}/{d.month-1:02d}/{d.day:02d}/{h:02d}h_ticks.bi5'
    for _ in range(3):
        r=subprocess.run(['curl','-s','-m','25','-w','%{http_code}','-o','-',u],capture_output=True); code=r.stdout[-3:]; b=r.stdout[:-3]
        if code==b'200':
            if not b: return None
            try: raw=lzma.decompress(b)
            except Exception: return None
            a=np.frombuffer(raw,dtype=np.dtype([('ms','>u4'),('ask','>u4'),('bid','>u4'),('av','>f4'),('bv','>f4')])); t0=int(D.datetime(d.year,d.month,d.day,h,tzinfo=D.timezone.utc).timestamp()*1000)
            return np.c_[t0+a['ms'].astype('i8'),a['ask'].astype('i8'),a['bid'].astype('i8')]
        if code==b'404': return None
    return code.decode()
if __name__=='__main__':
    for sym in('XAUUSD','USATECHIDXUSD','BTCUSD'):
        for d in(D.date(2024,3,12),D.date(2025,10,14),D.date(2026,11,17)):
            x=get(sym,d,15); print(sym,d,None if x is None else x if isinstance(x,str) else (len(x),x[0].tolist(),'spread med',np.median(x[:,1]-x[:,2])))
