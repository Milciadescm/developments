import sys, warnings; sys.path.insert(0,'.'); warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from fibfvg.longhold import load_long
rows=[]
for s in ("XAUUSD","XAGUSD","US500","NAS100","BTCUSD"):
    d=load_long(s); d=d[d.index>='2006-01-01']; d["dow"]=d.index.dayofweek
    d["wk"]=d.index.tz_localize(None).to_period("W-SUN")
    for wk,w in d.groupby("wk"):
        if set(w.dow)!={0,1,2,3,4} or len(w)<5: continue
        w=w[w.dow<=4].sort_values("dow"); m,t,we,th,fr=[w.iloc[i] for i in range(5)]
        leg=np.sign(t.Close-m.Open)
        if leg==0: continue
        hi12,lo12=max(m.High,t.High),min(m.Low,t.Low)
        rows.append(dict(s=s,y=wk.start_time.year,leg=leg,
            wed_retrace=np.sign(we.Close-we.Open)==-leg,
            tue_opp=np.sign(t.Close-t.Open)==-leg, thu_opp=np.sign(th.Close-th.Open)==-leg,
            leg2=(min(th.Low,fr.Low)<lo12) if leg<0 else (max(th.High,fr.High)>hi12),
            leg2_any=(min(we.Low,th.Low,fr.Low)<lo12) if leg<0 else (max(we.High,th.High,fr.High)>hi12),
            # extremo contrario de la semana (máximo si la semana es bajista) se hace lunes-miércoles
            week_dir=np.sign(fr.Close-m.Open),
            ext_day=int(w.High.values.argmax()) if fr.Close<m.Open else int(w.Low.values.argmin()),
            wed_ret_size=(we.High-t.Close)/(hi12-lo12) if leg<0 else (t.Close-we.Low)/(hi12-lo12)))
r=pd.DataFrame(rows)
def p(x): return f"{x.mean()*100:4.0f}%"
print("semanas:",len(r))
for name,x in [("TODOS",r)]+[(s,r[r.s==s]) for s in r.s.unique()]:
    a=x[x.y<2016]; b=x[x.y>=2016]
    print(f"{name:7s} miércoles retrocede {p(x.wed_retrace)} (martes {p(x.tue_opp)}, jueves {p(x.thu_opp)}) | "
          f"pierna 2 jue-vie supera extremo lun-mar {p(x.leg2)} | si miércoles retrocedió: {p(x[x.wed_retrace].leg2)} vs si no: {p(x[~x.wed_retrace].leg2)} | "
          f"mitades pierna2: {p(a.leg2)}/{p(b.leg2)}")
r2=r[r.week_dir!=0]
print("\nDía en que se forma el extremo CONTRARIO de la semana (el máximo de una semana bajista / mínimo de una alcista):")
print((r2.ext_day.value_counts(normalize=True).sort_index()*100).round(0).rename({0:"lun",1:"mar",2:"mié",3:"jue",4:"vie"}).to_string())
