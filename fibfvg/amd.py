"""Poder de 3 / AMD por sesiones (11 dic 2026): "Asia crea el rango, Londres continúa o manipula, NY distribuye".

Horas NY (M15). Asia = 20:00-24:00 de la tarde anterior. Londres = 02:00-05:00. NY = 09:30-16:00.
1) Frecuencias. Si Londres tomó un solo lado de Asia (alto o bajo):
   - manipulación: NY cierra (16:00) del otro lado del rango de Asia (lo cruzó entero);
   - continuación: NY cierra más allá del extremo de Londres;
   - sin resolver: en medio.
2) ¿Se puede saber en vivo? Lectura a las 09:30 NY:
   - si el precio volvió dentro del rango de Asia -> "manipulación": operar en contra del lado que tomó Londres,
     stop sobre el extremo de Londres (y de lo hecho hasta las 09:30) + spread + 0.1 ATR;
   - si sigue fuera de Asia -> "continuación": operar a favor, stop en el medio del rango de Asia.
   Objetivo 2R; salida a las 16:00 (cabe en las reglas de 24 h de GFT). Filtro: sesgo diario (cierre de ayer vs media 20 días).
    python -m fibfvg.amd [XAUUSD] -> results/amd_<SYM>.json
"""
import json
import sys

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .pips import PIP

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19").date()


def trade(ny, e, stop, dr, sp, R=2):
    if dr * (e - stop) <= 0: return None                # stop del lado equivocado (el precio ya cruzó): no se opera
    risk = abs(e - stop)
    if risk <= 2 * sp: return None
    tp = e + dr * R * risk
    px = None
    for _, b in ny.iterrows():
        if (b.Low <= stop) if dr == 1 else (b.High >= stop): px = stop; break
        if (b.High >= tp) if dr == 1 else (b.Low <= tp): px = tp; break
    if px is None: px = ny.Close.iloc[-1]
    return (dr * (px - e) - sp) / risk, dr * (px - e), risk


def main(sym="XAUUSD"):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    d["m"] = d.index.hour * 60 + d.index.minute
    d["dia"] = d.index.date
    day = d.groupby("dia").agg(H=("High", "max"), L=("Low", "min"), C=("Close", "last"))
    tr = pd.concat([day.H - day.L, (day.H - day.C.shift()).abs(), (day.L - day.C.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().shift()
    sesgo = np.sign(day.C.shift() - day.C.rolling(20).mean().shift())
    g = {k: v for k, v in d.groupby("dia")}
    dias = list(day.index)
    sp = SYMBOLS[sym].spread
    casos, ops = [], []
    for n in range(21, len(dias)):
        hoy, ayer = dias[n], dias[n - 1]
        if hoy not in g or ayer not in g: continue
        A = atr.get(hoy, np.nan)
        if not np.isfinite(A): continue
        a = g[ayer][g[ayer].m >= 1200]; x = g[hoy]
        ln = x[(x.m >= 120) & (x.m < 300)]; pre = x[(x.m >= 120) & (x.m < 570)]; ny = x[(x.m >= 570) & (x.m < 960)]
        if min(len(a), len(ln)) < 4 or len(ny) < 20: continue
        ah, al, lh, ll = a.High.max(), a.Low.min(), ln.High.max(), ln.Low.min()
        arriba, abajo = lh > ah, ll < al
        if arriba == abajo: continue
        lado = 1 if arriba else -1                          # lado que tomó Londres
        cierre = ny.Close.iloc[-1]
        if (lado == 1 and cierre < al) or (lado == -1 and cierre > ah): res = "manipulacion"
        elif (lado == 1 and cierre > lh) or (lado == -1 and cierre < ll): res = "continuacion"
        else: res = "sin_resolver"
        casos.append(dict(dia=str(hoy), lado=lado, resultado=res))
        # lectura en vivo a las 09:30
        e = ny.Open.iloc[0]
        dentro = al < e < ah
        if dentro:
            dr = -lado
            ext = pre.High.max() if lado == 1 else pre.Low.min()
            stop = ext + sp + 0.1 * A if dr == -1 else ext - sp - 0.1 * A
            lectura = "manipulacion"
        else:
            dr = lado
            stop = (ah + al) / 2
            lectura = "continuacion"
        t = trade(ny, e, stop, dr, sp)
        if t is None: continue
        r, bruto, risk = t
        ops.append(dict(dia=str(hoy), lectura=lectura, R=round(r, 3), pips=round(bruto / PIP[sym], 1), stop_pips=round(risk / PIP[sym], 1),
                        sesgo=bool(sesgo.get(hoy, 0) == dr), mitad=1 if hoy < SPLIT else 2, acerto=lectura == res))

    def st(z):
        if len(z) < 10: return dict(n=len(z))
        r = np.array([x["R"] for x in z]); h = np.array([x["mitad"] for x in z])
        eq, pk, dd = 1.0, 1.0, 0.0
        for v in r: eq *= 1 + 0.0075 * v; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
        return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                    gana=round(float((r > 0).mean()), 2), mitad1=round(float(r[h == 1].mean()), 3), mitad2=round(float(r[h == 2].mean()), 3),
                    caida_pct=round(100 * dd, 1), pips_media=round(float(np.mean([x["pips"] for x in z])), 1),
                    stop_pips_mediana=round(float(np.median([x["stop_pips"] for x in z]))))
    c = pd.DataFrame(casos)
    res = dict(simbolo=sym, dias_un_lado=len(c), resultado_pct=(100 * c.resultado.value_counts(normalize=True)).round(1).to_dict(),
               operaciones={f"{l}{' + sesgo' if s else ''}": st([x for x in ops if x["lectura"] == l and (x["sesgo"] or not s)])
                            for l in ("manipulacion", "continuacion") for s in (False, True)},
               lectura_0930_acierta_pct={l: round(100 * float(np.mean([x["acerto"] for x in ops if x["lectura"] == l])), 1)
                                         for l in ("manipulacion", "continuacion")})
    json.dump(res, open(f"results/amd_{sym}.json", "w"), indent=1, ensure_ascii=False)
    return res


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else "XAUUSD")
    print(r["simbolo"], "días con un solo lado tomado en Londres:", r["dias_un_lado"], r["resultado_pct"])
    print("acierto de la lectura de las 09:30:", r["lectura_0930_acierta_pct"])
    for k, v in r["operaciones"].items(): print("  ", k.ljust(24), v)
