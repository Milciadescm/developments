"""python -m fibfvg.ict_indicators -> results/ict_indicators.json
Lógica de los indicadores del usuario (reimplementada, solo investigación):
 - ICT Concepts [LuxAlgo]: estructura con pivotes ta.pivothigh(high,5,1)/pivotlow; MSS = primer quiebre contra la estructura
   (cambio de dirección), BOS = quiebre a favor; FVG = low > high[2] (alcista) / high < low[2] (bajista);
   Order Block = vela con el cuerpo más bajo (alcista) entre el swing roto y la vela que lo rompe (useBody=true).
 - KZP [TFO]: killzones NY: Asia 20-00, Londres 02-05, NY AM 09:30-11, NY PM 13:30-16 (almuerzo apagado); máximo/mínimo del día anterior.
Modelo: sesgo = estructura LuxAlgo en 4h; gatillo = MSS LuxAlgo en el marco bajo a favor del sesgo dentro de killzone;
entradas: E1 al cierre del MSS, E2 límite en el FVG del desplazamiento, E3 límite en el OB; stop bajo la mecha del barrido; 24 h máx.
Escala diaria (10 y 5 años, no hay intradía tan largo): sesgo semanal, MSS diario, DOL = máx/mín del mes anterior, 20 días máx."""
import json, sys, warnings; sys.path.insert(0,'.'); warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from fibfvg.engines import load
from fibfvg.longhold import load_long
from fibfvg.config import SYMBOLS
LEFT=5
def structure(H,L,C):
    """dir por barra (+1/-1) y eventos MSS: lista (i, lado, idx del swing roto)."""
    n=len(C); dirr=np.zeros(n); ev=[]; sh=sl=None; d=0
    for i in range(LEFT+1,n):
        j=i-1   # pivote con 5 a la izquierda y 1 a la derecha, confirmado en i
        if H[j]>H[j-LEFT:j].max() and H[j]>H[i]: sh=(j,H[j])
        if L[j]<L[j-LEFT:j].min() and L[j]<L[i]: sl=(j,L[j])
        if sh and C[i]>sh[1] and C[i-1]<=sh[1]:
            if d<1: ev.append((i,1,sh[0]))
            d=1; sh=None
        elif sl and C[i]<sl[1] and C[i-1]>=sl[1]:
            if d>-1: ev.append((i,-1,sl[0]))
            d=-1; sl=None
        dirr[i]=d
    return dirr,ev
def kz(ts):
    h,m=ts.hour,ts.minute
    return (2<=h<5) or (h==9 and m>=30) or h==10 or (h==13 and m>=30) or h in (14,15)
def engine(sym,d,htf_rule,use_kz,maxbars,dol):
    sp=SYMBOLS[sym].spread; H,L,C,O=[d[c].values for c in ("High","Low","Close","Open")]
    tr=np.maximum(H-L,np.maximum(abs(H-np.roll(C,1)),abs(L-np.roll(C,1)))); atr=pd.Series(tr).ewm(alpha=1/14).mean().values
    hb=d.resample(htf_rule).agg(dict(Open="first",High="max",Low="min",Close="last")).dropna()
    hdir,_=structure(hb.High.values,hb.Low.values,hb.Close.values)
    bias=pd.Series(hdir,index=hb.index).shift(1).reindex(d.index,method="ffill").fillna(0).values  # solo velas de 4h cerradas
    _,ev=structure(H,L,C); ny=d.index.tz_convert("America/New_York"); DOL=dol(d)
    out=[]; busy={}
    for i,side,js in ev:
        if bias[i]!=side or (use_kz and not kz(ny[i])) or i+2>=len(d): continue
        seg=slice(js,i+1)
        ext=L[seg].min() if side>0 else H[seg].max()
        st=ext-side*0.1*atr[i]
        # FVG del desplazamiento (el más cercano al precio) y OB (cuerpo extremo)
        fvg=None
        for k in range(max(js,2),i+1):
            if side>0 and L[k]>H[k-2]: fvg=L[k]
            if side<0 and H[k]<L[k-2]: fvg=H[k]
        body_lo=np.minimum(O[seg],C[seg]); body_hi=np.maximum(O[seg],C[seg])
        kob=int(np.argmin(body_lo)) if side>0 else int(np.argmax(body_hi))
        ob=body_hi[kob] if side>0 else body_lo[kob]
        for ename,lvl in (("E1 al cierre del MSS",None),("E2 límite en el FVG",fvg),("E3 límite en el OB",ob)):
            if busy.get(ename,-1)>=i: continue
            if lvl is None and ename!="E1 al cierre del MSS": continue
            if ename=="E1 al cierre del MSS": e,k0=C[i],i+1
            else:
                e=lvl
                if side*(C[i]-e)<=0: continue
                k0=None
                for k in range(i+1,min(i+17,len(d))):
                    if (side>0 and L[k]<=e) or (side<0 and H[k]>=e): k0=k;break
                    if (side>0 and H[k]>e+2*(e-st)) or (side<0 and L[k]<e-2*(st-e)): break  # se fue sin volver
                if k0 is None: continue
            risk=side*(e-st)
            if risk<3*sp: continue
            tg={"1R":e+side*risk,"2R":e+side*2*risk,"0.25 % (≈100 pips oro)":e*(1+side*0.0025),"0.5 % (≈200 pips oro)":e*(1+side*0.005)}
            dl=DOL[i,0] if side>0 else DOL[i,1]
            if not np.isnan(dl) and side*(dl-e)>0: tg["DOL"]=dl
            same_fill= ename!="E1 al cierre del MSS"
            for tn,t in tg.items():
                r=None
                for k in range(k0,min(k0+maxbars,len(d))):
                    if (side>0 and L[k]<=st) or (side<0 and H[k]>=st): r=-1.0;break
                    if k==k0 and same_fill: continue  # en la vela del llenado solo cuenta el stop (conservador)
                    if (side>0 and H[k]>=t) or (side<0 and L[k]<=t): r=abs(t-e)/risk;break
                if r is None: r=side*(C[min(k0+maxbars-1,len(d)-1)]-e)/risk
                out.append(dict(t=d.index[i],sym=sym,e=ename,obj=tn,r=r-sp/risk))
            busy[ename]=k0+maxbars
    return out
def dol_prev_day(d):
    ny=d.index.tz_convert("America/New_York"); day=ny.normalize()
    g=d.groupby(day).agg(dict(High="max",Low="min")); g=g.shift(1)
    return np.c_[g.High.reindex(day).values,g.Low.reindex(day).values]
def dol_prev_month(d):
    per=d.index.tz_localize(None).to_period("M"); g=d.groupby(per).agg(dict(High="max",Low="min")).shift(1)
    return np.c_[g.High.reindex(per).values,g.Low.reindex(per).values]
def stats(x,end):
    r=x.r.values
    if len(r)<10: return dict(n=len(r))
    mid=x.t.min()+(x.t.max()-x.t.min())/2
    eq=np.cumsum(r*0.75); dd=float(np.max(np.maximum.accumulate(np.r_[0,eq])[1:]-eq)) if len(eq) else 0
    return dict(n=len(r),R=round(r.mean(),3),t=round(r.mean()/(r.std(ddof=1)/np.sqrt(len(r))),2),
                aciertos=round(np.mean(r>0)*100),m1=round(x[x.t<mid].r.mean(),3),m2=round(x[x.t>=mid].r.mean(),3),
                caida_pct_075=round(dd,1),por_mes=round(len(r)/max(1,(x.t.max()-x.t.min()).days/30.44),1))
def main():
    END=pd.Timestamp("2026-11-22",tz="UTC")
    res={}
    # intradía: 4h -> 15m (BTC) y 4h -> 1h (5 mercados)
    intr=[]
    intr+=engine("BTCUSD",load("data/BTCUSD_M15.csv"),"4h",True,96,dol_prev_day)
    for s,f in (("XAUUSD","XAUUSD_H1"),("XAGUSD","XAGUSD_H1"),("US500","US500F_H1"),("NAS100","NAS100F_H1"),("BTCUSD","BTCUSD_H1")):
        tag=s+"_1h"; o=engine(s,load(f"data/{f}.csv"),"4h",True,24,dol_prev_day)
        for x in o: x["sym"]=tag
        intr+=o
    I=pd.DataFrame(intr)
    # escala diaria 2006-2026: semanal -> diario
    dl=[]
    for s in ("XAUUSD","XAGUSD","BTCUSD","US500","NAS100"):
        d=load_long(s); d.index=d.index+pd.Timedelta("12h")
        dl+=engine(s,d,"W",False,20,dol_prev_month)
    D=pd.DataFrame(dl)
    
    def show(df,label,years):
        x=df[df.t>=END-pd.DateOffset(years=years)]
        print(f"\n=== {label} — últimos {years} año(s) ===")
        for e in sorted(x.e.unique()):
            for o in ["1R","2R","0.25 % (≈100 pips oro)","0.5 % (≈200 pips oro)","DOL"]:
                y=x[(x.e==e)&(x.obj==o)]
                if len(y): print(f"  {e:22s} {o:24s} {stats(y,END)}")
    for yrs in (10,5,2,1): show(D,"ESCALA DIARIA (sesgo semanal, MSS diario, 5 mercados)",yrs)
    for yrs in (2,1): show(I[I.sym!="BTCUSD_1h"],"INTRADÍA (4h->15m BTC, 4h->1h oro, plata, S&P, Nasdaq), killzones",yrs)
    out={}
    for yrs in (10,5,2,1):
        for lab,df in (("diario",D),("intradia",I[I.sym!="BTCUSD_1h"])):
            x=df[df.t>=END-pd.DateOffset(years=yrs)]
            for (e,o),y in x.groupby(["e","obj"]):
                s=stats(y,END); out[f"{yrs}a | {lab} | {e} | {o}"]={k:(float(v) if not isinstance(v,int) else v) for k,v in s.items()}
    json.dump(out,open("results/ict_indicators.json","w"),indent=1,ensure_ascii=False)

if __name__ == "__main__":
    main()
