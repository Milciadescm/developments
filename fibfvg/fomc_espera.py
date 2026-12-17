"""Cuánto esperar después del FOMC antes de vender el barrido (prueba para el asistente CC_M1_Asistente.mq5, 11 dic 2026).
Igual que la variante B de fibfvg/fomc_barrido.py, pero con la espera en horas después de las 14:00 NY y el filtro de la
regla CC-M1 (ventas solo en la mitad cara del rango, compras en la barata): si el cierre de vuelta cae en la mitad
equivocada, se salta y se sigue esperando (así actúa el EA). Objetivo 3R, salida a los 7 días.
    python -m fibfvg.fomc_espera -> results/fomc_espera.json
"""
import json
import numpy as np
import pandas as pd
from fibfvg.fomc_barrido import load, FOMC, NY, SPLIT, SYM, SWAP_ANUAL, stats, peor_caida
from fibfvg.config import SYMBOLS
from fibfvg.pips import PIP
d, daily = load()
dias = list(daily.index)
def ev(dia, wait_h, filtro=True, R=3):
    if dia not in daily.index: return None
    i=dias.index(dia)
    if i<20 or i+6>=len(dias): return None
    t14=pd.Timestamp(f"{dia} 14:00",tz=NY)
    prev=d[(d.dia>=dias[i-5])&(d.index<t14)]; rh,rl=prev.High.max(),prev.Low.min(); eq=(rh+rl)/2
    wend=t14+pd.Timedelta(hours=wait_h); lim=wend+pd.Timedelta(hours=24)
    w=d[(d.index>=t14)&(d.index<=pd.Timestamp(f"{dias[i+6]} 16:45",tz=NY))]
    atr=daily.atr[dia]; sp=SYMBOLS[SYM].spread
    hi,lo=-1e9,1e9; dr=None
    for k,(ts,b) in enumerate(w.iterrows()):
        if ts>lim: break
        hi,lo=max(hi,b.High),min(lo,b.Low)
        if dr is None:
            if b.High>rh: dr=-1
            elif b.Low<rl: dr=1
        if dr is None or ts+pd.Timedelta(minutes=15)<wend: continue
        if not ((dr==-1 and b.Close<rh) or (dr==1 and b.Close>rl)): continue
        e=b.Close
        if filtro and ((dr==-1 and e<eq) or (dr==1 and e>eq)): continue
        stop=hi+sp+0.1*atr if dr==-1 else lo-sp-0.1*atr; risk=abs(e-stop); tp=e+dr*R*risk
        px=None
        rest=w.iloc[k+1:]; rest=rest[rest.index<=ts+pd.Timedelta(days=7)]
        for ts2,x in rest.iterrows():
            if (x.High>=stop) if dr==-1 else (x.Low<=stop): px,t2=stop,ts2;break
            if (x.Low<=tp) if dr==-1 else (x.High>=tp): px,t2=tp,ts2;break
        if px is None: px,t2=rest.Close.iloc[-1],rest.index[-1]
        br=dr*(px-e); sw=SWAP_ANUAL/365*e*max(0,(t2.date()-ts.date()).days)
        return dict(fomc=str(dia),lado=dr,mitad=1 if ts<SPLIT else 2,R_x=(br-sp-sw)/risk,pips_x=br/PIP[SYM])
    return None


def main():
    out = {}
    for wh in (1, 2, 3, 4, 6, 27):
        for f in (False, True):
            z = [x for x in (ev(a, wh, f) for a in FOMC) if x]
            out[f"espera_{wh}h_{'con' if f else 'sin'}_filtro"] = dict(stats(z, "x"), peor_caida_100k_pct=peor_caida(z, "x"))
    json.dump(out, open("results/fomc_espera.json", "w"), indent=1, ensure_ascii=False)
    return out


if __name__ == "__main__":
    for k, v in main().items():
        print(k, v)
