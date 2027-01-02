"""Ida y vuelta: compra en el OB de origen, cierre en la liquidez de arriba y venta de regreso al origen (13 dic 2026). Hipotético.

Pregunta del usuario: con el oro del 4 al 11 dic (origen 3,630.9 -> 3,858 -> 3,639), ¿qué confluencias pre-programadas harían
dos operaciones ganadoras: compra en el OB y, al cerrarla cerca de 3,800, venta de regreso al punto de origen?

Reglas en tiempo real (las zonas H4 solo existen DESPUÉS de que el precio se va; el bot compra el primer REGRESO a la zona):
  Pierna 1 (compra): primer toque de un +OB, +RB o +FVG H4 en discount (por debajo del equilibrio de la semana anterior).
    Entrada en el borde alto de la zona; stop = bajo de la zona - 0.1 x ATR diario.
    Objetivo = liquidez de arriba = alto de las últimas 20 velas H4 (BSL). Si el objetivo está a menos de 1.5R, no se opera.
  Pierna 2 (venta, solo si la pierna 1 llega al objetivo): venta en el objetivo; objetivo = la entrada de la pierna 1 (origen).
    Variante A: stop = objetivo + 0.5 x ATR diario.
    Variante B: igual, pero la venta espera un MSS M15 (cierre bajo el mínimo de las 8 velas previas) en las 4 h siguientes;
      stop = el alto desde el toque.
  Máximo 5 días por pierna. Si en una misma vela M15 se tocan stop y objetivo, cuenta como stop. Costo: spread.
Espejo para ventas (-OB/-RB/-FVG en premium, objetivo SSL, segunda pierna compra) en la variante "ambos".
    python -m fibfvg.vuelta -> results/vuelta.json
"""
import json

import numpy as np
import pandas as pd

from .framework import h4, estructuras
from .pips import PIP
from .smt import load, spread

SPLIT = pd.Timestamp("2025-08-19", tz="America/New_York").value
MERCADOS = ["XAUUSD", "XAGUSD", "NAS100", "US500", "BTCUSDT"]
DIA = 86400 * 10**9


def sim(H, L, C, j, fin, e, stop, tp, dr):
    """Desde la vela j+1. Devuelve (R, índice de salida, tocó objetivo)."""
    r = abs(e - stop)
    for m in range(j + 1, fin):
        if (L[m] <= stop) if dr == 1 else (H[m] >= stop): return -1.0, m, False
        if (H[m] >= tp) if dr == 1 else (L[m] <= tp): return abs(tp - e) / r, m, True
    m = fin - 1
    return ((C[m] - e) if dr == 1 else (e - C[m])) / r, m, False


def mercado(sym):
    d = load(sym); d.index = d.index.as_unit("ns")
    H, L, C = d.High.values, d.Low.values, d.Close.values
    T = d.index.asi8
    g = h4(d); est = estructuras(g)
    gH, gL, gT = g.High.values, g.Low.values, g.index.asi8
    x = d.copy(); x.index = x.index + pd.Timedelta(hours=6)
    dd = x.resample("1D").agg({"High": "max", "Low": "min"}).dropna(); dd = dd[dd.index.dayofweek < 5]
    atr = (dd.High - dd.Low).rolling(14).mean().shift(1)
    tdias = (dd.index - pd.Timedelta(hours=6)).asi8
    wk = x.resample("W-FRI").agg({"High": "max", "Low": "min"}).dropna()
    weq = ((wk.High + wk.Low) / 2).shift(1)
    tsem = (wk.index - pd.Timedelta(days=4, hours=6)).asi8
    pip = PIP.get(sym, PIP.get("BTCUSD", 1.0))
    filas = []
    for tipo, dr, lo, hi, tav in est:
        if tipo not in ("OB", "RB", "FVG"): continue
        j0 = np.searchsorted(T, tav)
        if j0 < 1 or j0 >= len(T): continue
        borde = hi if dr == 1 else lo
        if (C[j0 - 1] <= borde) if dr == 1 else (C[j0 - 1] >= borde): continue
        i = np.searchsorted(tsem, tav, "right") - 1
        if i < 0 or weq.iloc[i] != weq.iloc[i]: continue
        if dr == 1 and (lo + hi) / 2 >= weq.iloc[i]: continue
        if dr == -1 and (lo + hi) / 2 <= weq.iloc[i]: continue
        jf = np.searchsorted(T, tav + 5 * DIA)
        w = np.where(L[j0:jf] <= borde)[0] if dr == 1 else np.where(H[j0:jf] >= borde)[0]
        if not len(w): continue
        j = j0 + w[0]
        a = atr.iloc[max(np.searchsorted(tdias, T[j], "right") - 1, 0)]
        if a != a: continue
        e = borde
        stop = lo - 0.1 * a if dr == 1 else hi + 0.1 * a
        k = np.searchsorted(gT, T[j], "right") - 1  # vela H4 en curso; se usan las 20 anteriores cerradas
        if k < 21: continue
        tp = gH[k - 20:k].max() if dr == 1 else gL[k - 20:k].min()
        r1 = abs(e - stop)
        if abs(tp - e) < 1.5 * r1: continue
        # la vela del toque: si ya tocó el stop, pierde
        if (L[j] <= stop) if dr == 1 else (H[j] >= stop):
            R1, m, ok = -1.0, j, False
        else:
            R1, m, ok = sim(H, L, C, j, np.searchsorted(T, T[j] + 5 * DIA), e, stop, tp, dr)
        sp = spread(sym, e)
        fila = dict(t=T[j], dr=dr, tipo=tipo, R1=R1 - sp / r1, ok1=ok, stop1_pips=r1 / pip, obj1_pips=abs(tp - e) / pip,
                    mitad=1 if T[j] < SPLIT else 2, R2A=np.nan, R2B=np.nan)
        if ok:
            # pierna 2A: venta en el objetivo, stop +0.5 ATR, objetivo = origen (entrada de la pierna 1)
            e2 = tp; st2 = tp + 0.5 * a * dr; fin2 = np.searchsorted(T, T[m] + 5 * DIA)
            R2, _, _ = sim(H, L, C, m, fin2, e2, st2, e, -dr)
            fila["R2A"] = R2 - sp / abs(e2 - st2)
            fila["stop2A_pips"] = abs(e2 - st2) / pip; fila["obj2_pips"] = abs(e2 - e) / pip
            # pierna 2B: espera MSS M15 en las 4 h siguientes
            if m >= 8:
                ref = L[m - 8:m].min() if dr == 1 else H[m - 8:m].max()
                for q in range(m + 1, min(m + 17, len(C))):
                    if (C[q] < ref) if dr == 1 else (C[q] > ref):
                        st = H[m:q + 1].max() if dr == 1 else L[m:q + 1].min()
                        if abs(st - C[q]) > 0 and ((C[q] > e) if dr == 1 else (C[q] < e)):
                            R2, _, _ = sim(H, L, C, q, np.searchsorted(T, T[q] + 5 * DIA), C[q], st, e, -dr)
                            fila["R2B"] = R2 - sp / abs(st - C[q])
                        break
        filas.append(fila)
    return pd.DataFrame(filas)


def st(r, m):
    r = r.dropna(); m = m[r.index]
    if len(r) < 5: return dict(n=len(r))
    return dict(n=len(r), gana_pct=round(100 * (r > 0).mean(), 1), R=round(r.mean(), 3),
                t=round(r.mean() / r.std(ddof=1) * np.sqrt(len(r)), 2), m1=round(r[m == 1].mean(), 3), m2=round(r[m == 2].mean(), 3))


def main():
    out = {}
    for sym in MERCADOS:
        df = mercado(sym)
        res = {}
        for nom, z in (("compras (origen en discount)", df[df.dr == 1]), ("ambos lados", df)):
            res[nom] = {"pierna 1": st(z.R1, z.mitad), "llega al objetivo %": round(100 * z.ok1.mean(), 1),
                        "pierna 2A (stop 0.5 ATR)": st(z.R2A, z.mitad), "pierna 2B (MSS M15)": st(z.R2B, z.mitad),
                        "stop1 pips mediana": round(z.stop1_pips.median()), "obj1 pips mediana": round(z.obj1_pips.median())}
            if "stop2A_pips" in z:
                res[nom]["stop2A pips mediana"] = round(z.stop2A_pips.median()); res[nom]["obj2 pips mediana"] = round(z.obj2_pips.median())
            both = z[z.ok1].copy()
            res[nom]["las 2 ganan (2A) %"] = round(100 * (both.R2A > 0).mean() * z.ok1.mean(), 1) if len(both) else None
        out[sym] = res
        print(f"\n== {sym}")
        for k, v in res.items():
            print(f"  {k}:")
            for kk, vv in v.items(): print(f"     {kk:28s} {vv}")
    json.dump(out, open("results/vuelta.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
