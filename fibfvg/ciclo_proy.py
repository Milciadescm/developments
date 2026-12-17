"""Proyección a 15 años del ciclo FVG -> liquidez KZP (fibfvg/ciclo.py, entrada FVG-B, objetivo LIQ). 15 dic 2026. Hipotético.

1) Pips por mercado: operaciones al año, stop, objetivo y resultado medio en pips; pips al año (nunca se suman mercados).
2) Cuentas de $100, $400 y $2,500 (cuenta real): lotaje real (fibfvg/lotaje.py: riesgo / (stop en pips x valor del pip),
   redondeado hacia abajo; si sale menos de 0.01 no opera). Oro solo desde $5K (regla de cuentas pequeñas).
   Mercados: NAS100 + US500 (+ oro desde $5K). Riesgo 0.25 %, 0.5 % y 1 % por operación.
   Tope del broker (ecosistema): el saldo que opera no pasa de $100K; el exceso va al banco cada mes y no vuelve.
   Monte Carlo: 1,000 caminos de 180 meses sacando meses reales al azar (con reemplazo) del periodo 2022-09 a 2026-12.
   Escenarios: base (R histórico) y conservador (a cada operación se le resta la mitad del R medio de su mercado).
    python -m fibfvg.ciclo_proy -> results/ciclo_proy.json
"""
import json

import numpy as np
import pandas as pd

from .ciclo import NY, operaciones, cadena
from .config import SYMBOLS
from .pips import VALOR_PIP

SYMS = ["NAS100", "US500", "XAUUSD"]
TOPE, ORO_DESDE = 100_000, 5_000
CAMINOS, MESES = 1_000, 180
rng = np.random.default_rng(15)


def lote(sym, saldo, riesgo, stop_pips):
    s = SYMBOLS[sym]
    l = np.floor(saldo * riesgo / (stop_pips * VALOR_PIP[sym]) / s.lot_step + 1e-9) * s.lot_step
    return min(l, s.max_lot) if l >= s.min_lot else 0.0


def main():
    ops = []
    for sym in SYMS:
        for dr in (1, -1):
            ops += [o for o in operaciones(sym, dr) if o["en"] == "FVG-B" and o["obj"] == "LIQ"]
    df = pd.DataFrame(ops).sort_values("t")
    out = dict(nota="hipotético; FVG-B -> LIQ; M15 IC; lotaje real con 0.01 mínimo; tope $100K en el broker, exceso al banco")
    # 1) pips
    out["pips"] = {}
    print("== pips por mercado")
    for sym in SYMS + ["BTCUSD", "XAGUSD"]:
        g = df[df.sym == sym] if sym in SYMS else pd.DataFrame([o for dr in (1, -1) for o in operaciones(sym, dr) if o["en"] == "FVG-B" and o["obj"] == "LIQ"])
        a = (g.t.max() - g.t.min()).days / 365.25
        f = dict(operaciones=len(g), por_anio=round(len(g) / a), R=round(g.R.mean(), 3), aciertos_pct=round((g.R > 0).mean() * 100),
                 stop_pips=round(g.stop_pips.median()), objetivo_pips=round(g.obj_pips.median()),
                 pips_por_op=round(g.pips.mean(), 1), pips_ganadora=round(g[g.R > 0].pips.mean()), pips_perdedora=round(g[g.R <= 0].pips.mean()),
                 pips_por_anio=round(g.pips.sum() / a))
        out["pips"][sym] = f; print(" ", sym, f)
    # 2) meses reales
    df["mes"] = df.t.dt.tz_localize(None).dt.to_period("M")
    meses = pd.period_range(df.mes.min(), df.mes.max(), freq="M")
    porm = {m: df[df.mes == m][["sym", "R", "stop_pips"]].values for m in meses}
    lista = [porm[m] for m in meses]
    medio = df.groupby("sym").R.mean().to_dict()
    out["proyeccion"] = {}
    for esc in ("base", "conservador"):
        for cap in (100, 400, 2_500):
            for riesgo in (0.0025, 0.005, 0.01):
                fin = np.zeros((CAMINOS, 16)); dd = np.zeros(CAMINOS); salt = 0; total = 0
                for c in range(CAMINOS):
                    b, banco, pk, peor = float(cap), 0.0, float(cap), 0.0
                    fin[c, 0] = cap
                    for mm in range(MESES):
                        for sym, R, st in lista[rng.integers(len(lista))]:
                            if sym == "XAUUSD" and b < ORO_DESDE: continue
                            if esc == "conservador": R = R - medio[sym] / 2
                            total += 1
                            l = lote(sym, b, riesgo, st)
                            if l == 0: salt += 1; continue
                            b += l * st * VALOR_PIP[sym] * R
                            pk = max(pk, b); peor = max(peor, 1 - b / pk)
                            if b <= 0: b = 0; break
                        if b > TOPE: banco += b - TOPE; b = TOPE; pk = min(pk, TOPE)
                        if (mm + 1) % 12 == 0: fin[c, (mm + 1) // 12] = b + banco
                        if b <= 0: fin[c, (mm + 1) // 12:] = banco; break
                    dd[c] = peor
                fila = {}
                for y in (1, 3, 5, 10, 15):
                    p10, p50, p90 = np.percentile(fin[:, y], [10, 50, 90])
                    fila[f"año {y}"] = dict(peor_10=round(p10), mediana=round(p50), mejor_10=round(p90))
                fila["caida_p95_pct"] = round(float(np.percentile(dd, 95) * 100), 1)
                fila["sin_lote_pct"] = round(salt / max(total, 1) * 100, 1)
                k = f"{esc} | ${cap:,} | {riesgo*100:g} %"
                out["proyeccion"][k] = fila
                print(k, {y: fila[f"año {y}"]["mediana"] for y in (1, 3, 5, 10, 15)}, "p10 15a", fila["año 15"]["peor_10"],
                      "caída p95", fila["caida_p95_pct"], "sin lote", fila["sin_lote_pct"], flush=True)
    json.dump(out, open("results/ciclo_proy.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
