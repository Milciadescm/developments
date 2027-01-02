"""Piedra, papel o tijera entre las sesiones (idea del 11 dic 2026): Asia, Londres y NY AM; NY PM cierra el día y es el
punto de partida del día nuevo.

Para cada día (horas NY, M15):
  ASIA  = 20:00-24:00 de la tarde anterior.  LNDN = 02:00-05:00.  NYAM = 09:30-11:00.  NYPM = 13:30-16:00.
  Jugada de Londres contra Asia : "arriba" (tomó solo el alto de Asia), "abajo" (solo el bajo), "ambos", "dentro".
  Jugada de NY AM contra el rango previo (20:00-09:30): igual.
  Resultado del día en NY: cierre 16:00 menos apertura 09:30, en ATR diarios (positivo = sube).
Pregunta: ¿la jugada de Londres (y la de NY AM) predice hacia dónde termina NY? Se mira en las dos mitades (división 2025-08-19).
    python -m fibfvg.sesiones_rps [XAUUSD] -> results/sesiones_rps_<SYM>.json
"""
import json
import sys

import numpy as np
import pandas as pd

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19").date()


def jugada(h, l, ref_h, ref_l):
    a, b = h > ref_h, l < ref_l
    return "ambos" if a and b else "arriba" if a else "abajo" if b else "dentro"


def main(sym="XAUUSD"):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    d["m"] = d.index.hour * 60 + d.index.minute
    d["dia"] = d.index.date
    day = d.groupby("dia").agg(H=("High", "max"), L=("Low", "min"), C=("Close", "last"))
    tr = pd.concat([day.H - day.L, (day.H - day.C.shift()).abs(), (day.L - day.C.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().shift()
    g = {k: v for k, v in d.groupby("dia")}
    dias = list(day.index)
    filas = []
    for n in range(15, len(dias)):
        hoy, ayer = dias[n], dias[n - 1]
        if hoy not in g or ayer not in g or not np.isfinite(atr.get(hoy, np.nan)): continue
        a = g[ayer][g[ayer].m >= 1200]; x = g[hoy]
        ln = x[(x.m >= 120) & (x.m < 300)]; pre = pd.concat([a, x[x.m < 570]])
        nyam = x[(x.m >= 570) & (x.m < 660)]; ny = x[(x.m >= 570) & (x.m < 960)]
        if min(len(a), len(ln), len(nyam), len(ny)) < 4: continue
        A = atr[hoy]
        filas.append(dict(dia=str(hoy), mitad=1 if hoy < SPLIT else 2,
                          londres=jugada(ln.High.max(), ln.Low.min(), a.High.max(), a.Low.min()),
                          nyam=jugada(nyam.High.max(), nyam.Low.min(), pre.High.max(), pre.Low.min()),
                          ny_atr=(ny.Close.iloc[-1] - ny.Open.iloc[0]) / A,
                          nyam_a_cierre=(ny.Close.iloc[-1] - nyam.Close.iloc[-1]) / A))
    f = pd.DataFrame(filas)

    def resumen(z, col):
        r = z[col].values
        if len(r) < 10: return dict(n=len(r))
        return dict(n=len(r), media_atr=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                    sube_pct=round(100 * float((r > 0).mean()), 1),
                    mitad1=round(float(z[z.mitad == 1][col].mean()), 3), mitad2=round(float(z[z.mitad == 2][col].mean()), 3))
    res = dict(simbolo=sym, dias=len(f),
               frecuencia_londres=f.londres.value_counts(normalize=True).round(3).to_dict(),
               matriz_londres_vs_nyam=pd.crosstab(f.londres, f.nyam, normalize="index").round(3).to_dict(orient="index"),
               ny_segun_londres={k: resumen(z, "ny_atr") for k, z in f.groupby("londres")},
               resto_de_ny_segun_londres_y_nyam={f"{a}|{b}": resumen(z, "nyam_a_cierre") for (a, b), z in f.groupby(["londres", "nyam"])})
    json.dump(res, open(f"results/sesiones_rps_{sym}.json", "w"), indent=1, ensure_ascii=False)
    return res


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else "XAUUSD")
    print(r["simbolo"], "días", r["dias"], "Londres:", r["frecuencia_londres"])
    print("matriz Londres -> NY AM"); [print("  ", k, v) for k, v in r["matriz_londres_vs_nyam"].items()]
    print("NY 09:30-16:00 según Londres"); [print("  ", k, v) for k, v in r["ny_segun_londres"].items()]
    print("de las 11:00 a las 16:00 según Londres|NY AM"); [print("  ", k, v) for k, v in r["resto_de_ny_segun_londres_y_nyam"].items()]
