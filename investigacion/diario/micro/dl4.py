import sys,time; sys.path.insert(0,'/tmp/claude-0/s/006726243663/scratchpad'); from dl import *; import random
sym,part=sys.argv[1],int(sys.argv[2]); O=S.replace('tk/','tk2/'); random.seed(7); dias=[]; d=D.date(2025,1,6)
while d<D.date(2026,12,18):
    if d.weekday()<5: dias.append(d)
    d+=D.timedelta(1)
v=set(random.sample(dias,60)); r=[d for d in dias if d not in v]; random.seed(11); r=random.sample(r,60)[part::2]; f=0
def g(j):
    for i in range(4):
        x=get(sym,*j)
        if not isinstance(x,str): return x
        time.sleep(2+3*i)
    return x
t0=time.time()
for d in r:
    if time.time()-t0>540: break
    with F.ThreadPoolExecutor(2) as p: x=list(p.map(g,[(d,h) for h in range(12,20)]))
    f+=sum(isinstance(a,str) for a in x); x=[a for a in x if a is not None and not isinstance(a,str)]
    if x: np.concatenate(x).astype('i8').tofile(O+f'{sym}_{d}.bin')
print(sym,part,'horas fallidas',f)
