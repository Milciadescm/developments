import sys; QQ=sys.argv[1]; sys.argv=['x','x']; exec(open('/tmp/claude-0/s/006726243663/scratchpad/c6.py').read())
a=dict(cu=('REAL/CC_USTEC','NAS100.csv','USTEC',1.5,n),gu=('GFT/GFT_USTEC','NAS100.csv','USTEC',1.5,{}),cs=('REAL/CC_US500','US500.csv','US500',.5,sp),gs=('GFT/GFT_US500','US500.csv','US500',.5,sp))[QQ]
for v in(10,1,.1): 
    try: e=sim(a[0],a[1],a[2],'2025-01-01',100000,a[3],v,1,15,a[4]); print(QQ,v,'n',len(e),'dip',int((e.t.dt.hour<6).sum()) if len(e) else 0)
    except Exception as x: print(QQ,v,'0 operaciones',repr(x)[:80])
