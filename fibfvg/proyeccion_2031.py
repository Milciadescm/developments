"""Proyección 2027-2031, cuenta de fondeo (GFT) y cuenta real, año por año (16 dic 2026). Hipotético.

Reglas (CLAUDE.md, 16 dic 2026): GFT con P6 (Prop24 0.75 % + FVG a FVG 0.2 %, tope 1 %), retiro colchón de $1,000,
reparto 80 % cuenta real / 20 % gastos de vida, compra de cuentas hasta 10 y recompra; cuenta real con Ultimate C
(solo piezas aprobadas, 26 dic 2026; CUENTA_REAL=anterior repite la versión completa) SIEMPRE
(rendimientos mensuales del backtest nov 2022 - nov 2026, re-muestreados). 1,000 caminos desde el 4 ene 2027.
Por año: percentiles 5/50/95 de cada cifra (cada columna por separado) y cinco caminos completos elegidos por su saldo a fin de 2031.
    python -m fibfvg.proyeccion_2031 <carpeta largo3> -> results/proyeccion_2031.json
"""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMINOS = 1000
ANIOS = list(range(2027, 2032))


def main(carpeta):
    from .inyecciones import APR, INI_GFT, FIN, ULT, rend_mensuales
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar("2017-01-01", str(FIN.date()))
    from . import bola_nieve as B
    from . import completo_real
    from . import ultimate_real as U
    from .plan_cuentas import INICIO
    _, _, _, con_f2f = completo_real.construir()
    oo = [o for o in con_f2f if INI_GFT <= o[0] < FIN]
    anterior = os.environ.get("CUENTA_REAL") == "anterior"      # Ultimate completo (antes del 26 dic 2026)
    RU = rend_mensuales(U, oo, ULT if anterior else APR)
    meses_gft = pickle.load(open(os.path.join(REPO, "data/largo/meses_P6.pkl"), "rb"))
    fechas = pd.bdate_range(INICIO, "2032-01-05"); B.ANIOS = 5
    rng = np.random.default_rng(20261217)
    lista = list(pd.period_range("2027-01", "2031-12", freq="M").astype(str))
    P = []
    for p in range(CAMINOS):
        x = B.camino(meses_gft, rng, 0.0, 0.0, fechas, True, "colchon1000", 0.20)
        real0 = pd.Series([x["mensual"].get(m, [0, np.nan, 0])[1] for m in lista]).ffill().fillna(2_500).values
        iny = np.diff(np.r_[2_500.0, real0])
        r = RU[rng.integers(0, len(RU), len(lista))]
        b, sal = 2_500.0, []
        for k in range(len(lista)):
            b = max(b * (1 + r[k]) + iny[k], 0.0); sal.append(b)
        filas = {}
        ini = 2_500.0
        for y in ANIOS:
            ix = [k for k, m in enumerate(lista) if m.startswith(str(y))]
            a = x["anual"].get(y, {}); fin = sal[ix[-1]]; iy = float(iny[ix].sum())
            idx = np.cumprod(1 + r[ix]); dd = float(np.max(1 - idx / np.maximum.accumulate(np.r_[1.0, idx])[1:]))
            filas[y] = dict(retiros_gft=a.get("pagado", 0.0), gastos_vida=0.2 * a.get("pagado", 0.0), cuentas_fin=a.get("vivas", 0),
                            compradas=a.get("compras", 0), recompradas=a.get("recompras", 0), quemadas=a.get("quemadas", 0),
                            inyeccion_neta=iy, saldo_inicio=ini, ganancia_bot=fin - ini - iy, saldo_fin=fin,
                            rend_bot_pct=100 * (float(idx[-1]) - 1), peor_caida_pct=100 * dd)
            ini = fin
        P.append(dict(filas=filas, primer=x["primer"], diez=x["diez"]))
    out = dict(nota="hipotético; ver encabezado de fibfvg/proyeccion_2031.py", caminos=CAMINOS, percentiles={}, caminos_elegidos={})
    campos = list(P[0]["filas"][2027].keys())
    for y in ANIOS:
        out["percentiles"][y] = {c: {q: round(float(np.percentile([p["filas"][y][c] for p in P], q)), 1) for q in (5, 50, 95)} for c in campos}
    fin = np.array([p["filas"][2031]["saldo_fin"] for p in P]); o = np.argsort(fin)
    for et, i in (("peor de todos", o[0]), ("peor 5 %", o[int(0.05 * CAMINOS)]), ("mediana", o[CAMINOS // 2]),
                  ("mejor 5 %", o[int(0.95 * CAMINOS)]), ("mejor de todos", o[-1])):
        out["caminos_elegidos"][et] = {y: {c: round(v, 1) for c, v in f.items()} for y, f in P[i]["filas"].items()}
    tot = np.array([sum(p["filas"][y]["retiros_gft"] for y in ANIOS) for p in P])
    out["resumen"] = dict(retiros_gft_2027_2031={q: round(float(np.percentile(tot, q))) for q in (0, 5, 50, 95, 100)},
                          saldo_real_2031={q: round(float(np.percentile(fin, q))) for q in (0, 5, 50, 95, 100)},
                          sin_ningun_retiro_pct=round(100 * float((tot == 0).mean()), 1),
                          primer_retiro={q: str(pd.Series([p["primer"][0] for p in P if p["primer"]]).quantile(q / 100).date()) for q in (5, 50, 95)},
                          primer_retiro_monto_mediano=round(float(np.median([p["primer"][1] for p in P if p["primer"]]))),
                          diez_cuentas={q: str(pd.Series([p["diez"] for p in P if p["diez"] is not None]).quantile(q / 100).date()) for q in (5, 50, 95)},
                          llegan_a_10_pct=round(100 * float(np.mean([p["diez"] is not None for p in P])), 1),
                          real_bajo_100k_2031_pct=round(100 * float((fin < 100_000).mean()), 1))
    for y in ANIOS: print(y, json.dumps({c: out["percentiles"][y][c] for c in ("retiros_gft", "cuentas_fin", "quemadas", "inyeccion_neta", "ganancia_bot", "saldo_fin", "peor_caida_pct")}))
    print(out["resumen"])
    json.dump(out, open(os.path.join(REPO, "results/proyeccion_2031_anterior.json" if anterior else "results/proyeccion_2031.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
