"""Proyección 2027-2041 con los presets ganadores de la prueba con toda la historia (16 dic 2026). Hipotético.

ACTUALIZACIÓN 16 dic 2026 (noche): colchón de $1,000 aprobado como regla de retiro; cada pago va 80 % a la cuenta real y 20 % a
gastos de vida (GASTO_VIDA). Hito: 2033, lanzamiento del fondo de inversión con nuestros resultados.
ACTUALIZACIÓN 16 dic 2026 (tarde): preset P6 (sin setup B en Nasdaq, data/largo/meses_P6.pkl de fibfvg/retiros.py) y regla de
retiro "colchon1000": cuando nuestro 80 % llega a $3,000 se retira todo menos $1,000 que se queda de colchón
(fibfvg/retiros.pagar). Se compara con "todo" (la regla anterior). Lo de abajo describe la versión anterior (P2).

Fondeo (GFT): preset P2 = Prop24 V2.02 en S&P y Nasdaq (sin BTC, sin filtro) 0.75 % + FVG a FVG 0.2 %; meses reales nov 2022 -
dic 2026 (fibfvg/completo.py -> data/largo/meses_P2.pkl), re-muestreados por meses completos.
Reglas de dinero: bola de nieve con recompra (fibfvg/bola_nieve.camino): todo pago a la cuenta real, 50-75 % compra cuentas
hasta 10, recompra de quemadas desde la cuenta real.
Cuenta real (fibfvg/completo_real.py, Monte Carlo de 36 meses, nov 2022 - dic 2026):
  base        : < $100K Ultimate sin BTC en el Bot 24 h + F2F 1 % (mediana +177 %/año); >= $100K prudente + F2F 0.5 % (+74 %/año)
  conservador : las mismas, 10 % peor de los caminos (+75 %/año y +46 %/año)
  preset anterior (Ultimate sin F2F / prudente): mediana +48 %/año y +14 %/año
  sin crecimiento del bot real: solo depósitos de GFT
1,000 caminos, 4 ene 2027 -> 31 dic 2041.
    python -m fibfvg.proyeccion_2041 -> results/proyeccion_2041.json
"""
import json
import os
import pickle

import numpy as np
import pandas as pd

from . import bola_nieve as B
from .plan_cuentas import INICIO

ESC = {"Base (nuevo preset, mediana)": (1.77, 0.74), "Conservador (nuevo preset, 10 % peor)": (0.75, 0.46),
       "Preset anterior (sin F2F)": (0.478, 0.137), "Sin crecimiento del bot real": (0.0, 0.0)}
CAMINOS = 1000
GASTO_VIDA = 0.20
CORRER = ("Preset anterior (sin F2F)", "Sin crecimiento del bot real")


def main():
    B.ANIOS = 15
    meses = pickle.load(open("data/largo/meses_P6.pkl", "rb"))
    fechas = pd.bdate_range(INICIO, "2042-01-05")
    out = dict(nota="hipotético; ver encabezado de fibfvg/proyeccion_2041.py",
               gft_historia=dict(meses=len(meses), media_mes_pct=round(float(np.mean([m.sum() for m in meses])) * 100, 2),
                                 meses_negativos=int(sum(m.sum() < 0 for m in meses))))
    P = lambda x, q: float(np.nanpercentile(x, q)) if len(x) else float("nan")
    for nom, (gu, gp), modo in [(k, v, "colchon1000") for k, v in ESC.items() if k in CORRER]:
        rng = np.random.default_rng(16122026)
        R = [B.camino(meses, rng, gu, gp, fechas, True, modo, GASTO_VIDA) for _ in range(CAMINOS)]
        prim = [((x["primer"][0] - INICIO).days, x["primer"][1]) for x in R if x["primer"]]
        dm = [(x["meta"][0] - INICIO).days if x["meta"] else np.nan for x in R]
        d10 = [(x["diez"] - INICIO).days if x["diez"] else np.nan for x in R]
        f = lambda d: str((INICIO + pd.Timedelta(days=d)).date()) if d == d else "nunca"
        e = dict(regla_retiro=modo, gasto_vida=GASTO_VIDA, primer_pago=dict(fecha=f(P([p[0] for p in prim], 50)), monto=round(P([p[1] for p in prim], 50))),
                 diez_cuentas=f(P(d10, 50)), meta_500k=dict(mediana=f(P(dm, 50)), rapida_p10=f(P(dm, 10)), lenta_p90=f(P(dm, 90))),
                 anios={})
        acum = np.zeros(CAMINOS)
        for y in range(2027, 2042):
            A = [x["anual"].get(y, {}) for x in R]
            pag = np.array([a.get("pagado", 0.0) for a in A]); acum = acum + pag
            e["anios"][y] = dict(cuentas=round(P([a.get("vivas", 0) for a in A], 50)), pagado_gft=round(P(pag, 50)),
                                 pagado_acumulado=round(P(acum, 50)),
                                 cuenta_real=round(P([a.get("real", np.nan) for a in A], 50)),
                                 cuenta_real_p10=round(P([a.get("real", np.nan) for a in A], 10)),
                                 recompras=round(float(np.mean([a.get("recompras", 0) for a in A])), 1),
                                 gastos_vida_acumulado=round(P([a.get("gastos", np.nan) for a in A], 50)),
                                 gastos_vida_anio=round(P([a.get("gastos", 0) - (x["anual"].get(y - 1, {}).get("gastos", 0) if y > 2027 else 0)
                                                           for a, x in zip(A, R)], 50)))
        # mes a mes 2027-2028: probabilidad de recibir al menos un pago, depósito y saldo de la cuenta real (medianas)
        e["meses"] = {}
        for m in pd.period_range("2027-01", "2028-12", freq="M").astype(str):
            M = [x["mensual"].get(m, [0.0, np.nan, 0]) for x in R]
            dep = [v[0] for v in M if v[2] > 0]
            e["meses"][m] = dict(prob_pago_pct=round(100 * len(dep) / CAMINOS), deposito_mediano=round(P(dep, 50)) if dep else 0,
                                 deposito_promedio=round(sum(dep) / CAMINOS), cuenta_real=round(P([v[1] for v in M], 50)))
        out[nom] = e
        print("\n==", nom, e["primer_pago"], e["diez_cuentas"], e["meta_500k"])
        for y, v in e["anios"].items(): print("  ", y, v)
    json.dump(out, open("results/proyeccion_2041.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
