"""CC-AMD + sesgo semanal, diario y coherencia del día anterior (11 dic 2026).
Preguntas: (1) ¿el sesgo dice de antemano qué lado de Asia tomará Londres? (2) ¿filtrar CC-AMD por el sesgo sube el R?
Sesgo W vela = vela de la semana anterior; W media = cierre de la semana anterior vs media de 4 semanas;
D = cierre de ayer vs media de 20 días; ayer = dirección de la vela diaria de ayer.
    python -m fibfvg.amd_sesgo -> results/amd_sesgo.json
"""
import json

import numpy as np
import pandas as pd

from . import amd as m
from .config import SYMBOLS


def st(r, h):
    r = np.array(r, float); h = np.array(h)
    if len(r) < 10: return dict(n=len(r))
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                mitad1=round(float(r[h == 1].mean()), 3), mitad2=round(float(r[h == 2].mean()), 3))


def uno(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True); d.index = d.index.tz_convert(m.NY)
    d["m"] = d.index.hour * 60 + d.index.minute; d["dia"] = d.index.date
    day = d.groupby("dia").agg(O=("Open", "first"), H=("High", "max"), L=("Low", "min"), C=("Close", "last"))
    di = pd.to_datetime(day.index); wper = di.to_period("W-FRI")
    wk = day.groupby(wper).agg(O=("O", "first"), C=("C", "last"))
    sw = pd.Series(np.sign((wk.C.shift() - wk.O.shift()).reindex(wper).values), index=day.index)
    sw4 = pd.Series(np.sign((wk.C.shift() - wk.C.rolling(4).mean().shift()).reindex(wper).values), index=day.index)
    sd = np.sign(day.C.shift() - day.C.rolling(20).mean().shift())
    ay = np.sign((day.C - day.O).shift())
    g = {k: v for k, v in d.groupby("dia")}; dias = sorted(g); sp = SYMBOLS[sym].spread
    lados, ops = [], []
    for n in range(25, len(dias)):
        hoy, ayer = dias[n], dias[n - 1]; a = g[ayer][g[ayer].m >= 1200]; x = g[hoy]
        ln = x[(x.m >= 120) & (x.m < 300)]; ny = x[(x.m >= 570) & (x.m < 960)]
        if min(len(a), len(ln)) < 4 or len(ny) < 10: continue
        ah, al, lh, ll = a.High.max(), a.Low.min(), ln.High.max(), ln.Low.min()
        if (lh > ah) == (ll < al): continue
        lado = 1 if lh > ah else -1
        lados.append(dict(lado=lado, sw=sw[hoy], sw4=sw4[hoy], sd=sd[hoy], ay=ay[hoy]))
        e = ny.Open.iloc[0]
        if al < e < ah: continue
        t = m.trade(ny, e, (ah + al) / 2, lado, sp, 2)
        if t: ops.append(dict(R=t[0], h=1 if hoy < m.SPLIT else 2, sw=sw[hoy] == lado, sw4=sw4[hoy] == lado, sd=sd[hoy] == lado, ay=ay[hoy] == lado))
    L = pd.DataFrame(lados); O = pd.DataFrame(ops)
    pred = {k: round(100 * float((L[L[k] != 0].lado == L[L[k] != 0][k]).mean()), 1) for k in ("sw", "sw4", "sd", "ay")}
    filt = {"todas": O.R == O.R, "W vela": O.sw, "W media": O.sw4, "D": O.sd, "ayer": O.ay, "W media + D": O.sw4 & O.sd,
            "W + D + ayer": O.sw4 & O.sd & O.ay, "contra W y D": ~O.sw4 & ~O.sd}
    return dict(londres_toma_el_lado_del_sesgo_pct=pred, cc_amd={k: st(O[f].R, O[f].h) for k, f in filt.items()})


if __name__ == "__main__":
    r = {s: uno(s) for s in ("XAUUSD", "NAS100", "US500", "BTCUSD")}
    json.dump(r, open("results/amd_sesgo.json", "w"), indent=1, ensure_ascii=False)
    for s, v in r.items(): print(s, v["londres_toma_el_lado_del_sesgo_pct"], v["cc_amd"]["W media + D"])
