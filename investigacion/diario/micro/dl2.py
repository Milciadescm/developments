import sys; sys.path.insert(0,'/tmp/claude-0/s/006726243663/scratchpad'); from dl import *; import random
sym=sys.argv[1]; random.seed(7); dias=[]; d=D.date(2025,1,6)
while d<D.date(2026,12,18):
    if d.weekday()<5: dias.append(d)
    d+=D.timedelta(1)
dias=sorted(random.sample(dias,60)); J=[(d,h) for d in dias for h in range(12,20)]
with F.ThreadPoolExecutor(12) as p: r=list(p.map(lambda j:get(sym,*j),J))
n=0; bad=sum(isinstance(x,str) for x in r)
for d in dias:
    x=[a for (q,h),a in zip(J,r) if q==d and a is not None and not isinstance(a,str)]
    if x: np.concatenate(x).astype('i8').tofile(S+f'{sym}_{d}.bin'); n+=1
print(sym,'dias',n,'horas fallidas',bad,'ticks',sum(len(a) for a in r if a is not None and not isinstance(a,str)))
