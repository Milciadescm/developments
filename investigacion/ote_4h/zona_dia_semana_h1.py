"""Version de dia y semana: zona diaria (CISD de velas D1) o de 4H, confirmacion en H1. Mismo motor que ote.py sobre velas H1."""
import sys; s=sys.argv[1]; z,b=open('/tmp/claude-0/s/006726243663/scratchpad/ote.py').read().split("VAR={}")
import re
for tf,h,busca,conf,mx in(('4h',4,240,24,120),('1D',24,720,48,480)):
    a=z.replace("x=x[x.index>='2018-01-01']; x.index=x.index+pd.Timedelta(hours=7);","x=x[x.index>='2018-01-01']; x.index=x.index+pd.Timedelta(hours=7); x=x.resample('1h').agg(dict(Open='first',High='max',Low='min',Close='last')).dropna();").replace("resample('4h')",f"resample('{tf}')").replace("Timedelta(hours=4)",f"Timedelta(hours={h})").replace("q0+960",f"q0+{busca}").replace("t+96",f"t+{conf}")
    sys.argv=['ote',s]; exec(a)
    for nom,kw in {'liquidez':{},'liq+OTE':dict(ote=1),'liq+tend':dict(tend=1),'2R':dict(obj=2),'2R+OTE':dict(obj=2,ote=1),'3R':dict(obj=3)}.items():
        for hn,v,no in((f'REAL {mx//24}d',mx,True),('GFT 24h',23,False)):
            p=corre_(SG,vel=v,noche=no,**kw)
            if len(p)<25: continue
            r=p.R; t=r.mean()/r.std()*len(r)**.5; A,B=r[p.t<SPL].mean(),r[p.t>=SPL].mean(); y=(p.t.max()-p.t.min()).days/365.25; print(f"{s} zona {tf} conf H1 {hn:9} {nom:9} n {len(r):4} ({len(r)/y:.0f}/a) {100*r.mean():+6.1f} t {t:+.2f} win {100*(r>0).mean():.0f} antes {100*A:+.0f} desp {100*B:+.0f}"+('  <<<' if t>=2 and A>0 and B>0 else ''))
