"""Confluencias: ¿sube el acierto de dirección cuando se juntan los hechos que se repiten >= 58 %? (13 dic 2026). Hipotético.

A las 09:30 NY de cada día hábil se leen 5 señales que el bot conoce en ese momento (+1 compra, -1 venta, 0 nada):
  asia   : Londres/madrugada tomó un solo lado de Asia (20-24 NY) y el precio sigue fuera de ese lado (continuación 65-74 %).
  to     : precio vs apertura de medianoche (true open del día).
  semana : precio vs true open semanal (lunes 18:00 NY); el lunes = 0.
  W      : sesgo semanal (cierre de la semana anterior vs media de 4 cierres semanales).
  D      : sesgo diario (cierre de ayer vs media de 20 días).
Resultado: dirección del precio de 09:30 al cierre de las 16:00 NY (lo que ganaría una operación abierta a las 09:30).
Se mide el acierto de cada señal sola y el de los días en que k señales coinciden y ninguna se opone.
También: movimiento medio a favor en múltiplos del ATR diario y en pips, y acierto en cada mitad de los datos.
    python -m fibfvg.confluencia -> results/confluencia.json
"""
import json

import numpy as np
import pandas as pd

from .pips import PIP
from .smt import load

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19")
MERCADOS = ["XAUUSD", "XAGUSD", "NAS100", "US500", "BTCUSDT", "ETHUSDT"]
SENALES = ["asia", "to", "semana", "W", "D"]
PIPS = {**PIP, "BTCUSDT": 1.0, "ETHUSDT": 0.1}


def main(sym):
    d = load(sym); d.index = d.index.tz_localize(None)
    td = (d.index + pd.Timedelta(hours=6)).normalize()
    g = d.groupby(td).agg(O=("Open", "first"), H=("High", "max"), L=("Low", "min"), C=("Close", "last"))
    g = g[g.index.dayofweek < 5]
    sD = pd.Series(np.where(g.C > g.C.rolling(20).mean(), 1, -1), index=g.index).shift(1)
    sem = g.index - pd.to_timedelta(g.index.dayofweek, unit="D")
    wc = g.C.groupby(sem).last()
    sW = pd.Series(np.where(wc > wc.rolling(4).mean(), 1, -1), index=wc.index).shift(1)
    tr = pd.concat([g.H - g.L, (g.H - g.C.shift()).abs(), (g.L - g.C.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().shift(1)
    filas = []
    for dia in g.index[25:]:
        f = dia.normalize()
        if f.dayofweek > 4: continue
        x = d[(d.index >= f - pd.Timedelta(hours=4)) & (d.index < f + pd.Timedelta(hours=16))]
        a = x[x.index < f]; m = x[(x.index >= f) & (x.index < f + pd.Timedelta(hours=9, minutes=30))]
        n = x[x.index >= f + pd.Timedelta(hours=9, minutes=30)]
        if len(a) < 12 or len(m) < 30 or len(n) < 20: continue
        p = n.Open.iloc[0]; c = n.Close.iloc[-1]
        ah, al = a.High.max(), a.Low.min()
        th, tl = m.High.max() > ah, m.Low.min() < al
        asia = (1 if (th and p > ah) else 0) if th != tl and th else ((-1 if p < al else 0) if th != tl and tl else 0)
        to = int(np.sign(p - m.Open.iloc[0]))
        lunes = f - pd.Timedelta(days=f.dayofweek)
        wk = d[(d.index >= lunes - pd.Timedelta(hours=6) + pd.Timedelta(days=1))]
        semana = 0 if f.dayofweek == 0 or not len(wk) else int(np.sign(p - wk.Open.iloc[0]))
        k = sem[g.index.get_loc(dia)]
        fila = dict(fecha=f, asia=asia, to=to, semana=semana, W=int(sW.get(k, 0) or 0), D=int(sD.get(dia, 0) or 0),
                    mov=c - p, atr=atr.get(dia, np.nan), mitad=1 if f < SPLIT else 2)
        filas.append(fila)
    z = pd.DataFrame(filas).dropna()
    z["real"] = np.sign(z.mov)
    out = {"dias": len(z), "solas": {}, "confluencia": {}}
    for s in SENALES:
        q = z[z[s] != 0]
        ok = (np.sign(q[s]) == q.real)
        out["solas"][s] = dict(dias=len(q), acierto_pct=round(100 * float(ok.mean()), 1),
                               mitades=[round(100 * float(ok[q.mitad == h].mean()), 1) for h in (1, 2)])
    S = z[SENALES].values
    pos, neg = (S > 0).sum(1), (S < 0).sum(1)
    for kk in range(1, 6):
        for dr, cnt, opp in ((1, pos, neg), (-1, neg, pos)):
            pass
        sel = ((pos >= kk) & (neg == 0)) | ((neg >= kk) & (pos == 0))
        q = z[sel]; dr = np.where(pos[sel] > 0, 1, -1)
        if len(q) < 10: out["confluencia"][f">= {kk} de acuerdo, 0 en contra"] = dict(dias=len(q)); continue
        ok = dr == q.real.values
        favor = dr * q.mov.values
        out["confluencia"][f">= {kk} de acuerdo, 0 en contra"] = dict(
            dias=len(q), pct_de_los_dias=round(100 * len(q) / len(z), 1), acierto_pct=round(100 * float(ok.mean()), 1),
            mitades=[round(100 * float(ok[q.mitad.values == h].mean()), 1) for h in (1, 2)],
            mov_medio_atr=round(float(np.mean(favor / q.atr.values)), 3),
            mov_medio_pips=round(float(np.mean(favor) / PIPS[sym]), 1))
    return out


if __name__ == "__main__":
    todo = {}
    for s in MERCADOS:
        todo[s] = r = main(s)
        print(s, r["dias"], {k: v["acierto_pct"] for k, v in r["solas"].items()})
        for k, v in r["confluencia"].items(): print("   ", k, v)
    json.dump(todo, open("results/confluencia.json", "w"), indent=1, ensure_ascii=False)
