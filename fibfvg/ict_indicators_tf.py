"""Misma regla de ict_indicators (sesgo LuxAlgo en el marco alto, MSS LuxAlgo en el bajo, killzones TFO) en cada marco de tiempo
disponible, relación ~16x como 4h->15m: BTC 4h->30m y 1h->5m; oro, plata, S&P, Nasdaq diario->1h; 5 mercados mensual->diario.
    python -m fibfvg.ict_indicators_tf -> results/ict_indicators_tf.json"""
from .ict_indicators import engine, stats, dol_prev_day, dol_prev_month, load, load_long
import json
import pandas as pd, numpy as np
END=pd.Timestamp("2026-11-22",tz="UTC")
def rs(d,r): return d.resample(r).agg(dict(Open="first",High="max",Low="min",Close="last")).dropna()
sets={}
b15=load("data/BTCUSD_M15.csv"); b5=load("data/BTCUSD_M5.csv")
sets["BTC 4h→30m (killzones)"]=engine("BTCUSD",rs(b15,"30min"),"4h",True,48,dol_prev_day)
sets["BTC 1h→5m (killzones)"]=engine("BTCUSD",b5,"1h",True,288,dol_prev_day)
x=[]
for s,f in (("XAUUSD","XAUUSD_H1"),("XAGUSD","XAGUSD_H1"),("US500","US500F_H1"),("NAS100","NAS100F_H1")):
    x+=engine(s,load(f"data/{f}.csv"),"1D",True,24,dol_prev_day)
sets["Oro, plata, S&P, Nasdaq diario→1h (killzones)"]=x
x=[]
for s in ("XAUUSD","XAGUSD","BTCUSD","US500","NAS100"):
    d=load_long(s); d.index=d.index+pd.Timedelta("12h"); x+=engine(s,d,"ME",False,20,dol_prev_month)
sets["5 mercados mensual→diario"]=x
OBJ=["1R","2R","0.25 % (≈100 pips oro)","0.5 % (≈200 pips oro)","DOL"]
for name,tr in sets.items():
    df=pd.DataFrame(tr); first=df.t.min()
    print(f"\n##### {name}  (datos desde {first.date()})")
    for yrs in (10,5,2,1):
        if END-pd.DateOffset(years=yrs) < first-pd.DateOffset(days=60): continue
        z=df[df.t>=END-pd.DateOffset(years=yrs)]
        print(f"  -- últimos {yrs} año(s)")
        for e in sorted(z.e.unique()):
            for o in OBJ:
                y=z[(z.e==e)&(z.obj==o)]
                if len(y)>=10:
                    s=stats(y,END); print(f"     {e:22s} {o:24s} n={s['n']:4d} R={s['R']:+.3f} t={s['t']:+.2f} gana={s['aciertos']:3d}% mitades {s['m1']:+.3f}/{s['m2']:+.3f} caída={s['caida_pct_075']:.1f}% {s['por_mes']}/mes")
out={}
for name,tr in sets.items():
    df=pd.DataFrame(tr)
    for yrs in (10,5,2,1):
        z=df[df.t>=END-pd.DateOffset(years=yrs)]
        if END-pd.DateOffset(years=yrs) < df.t.min()-pd.DateOffset(days=60): continue
        for (e,o),y in z.groupby(["e","obj"]):
            if len(y)>=10: out[f"{name} | {yrs}a | {e} | {o}"]={k:float(v) for k,v in stats(y,END).items()}
json.dump(out,open("results/ict_indicators_tf.json","w"),indent=1,ensure_ascii=False)
