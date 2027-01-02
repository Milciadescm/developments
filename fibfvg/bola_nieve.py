"""Bola de nieve (decisión del 15 dic 2026): TODO lo que pagan las cuentas GFT se deposita en la cuenta real, con regla de
recompra de cuentas quemadas, hasta que la cuenta real llegue a $500K o genere más de $10K al mes. Hipotético.

Reglas simuladas:
  * Inicio 4 ene 2027: 1 cuenta GFT Instant Premium $100K ($760, pagada aparte) + cuenta real $2,500.
  * Bot de fondeo: Prop24 V2.02 (0.75 %) + FVG a FVG (0.2 %), mismas reglas GFT que fibfvg/plan_cuentas.py
    (6 % trailing, pago cada 14 días con 5 días rentables, 80 %). Todas las cuentas operan el mismo bot.
  * Cada pago entra entero a la cuenta real. Mientras haya menos de 10 cuentas, la cuenta real compra cuentas nuevas con el
    50 % del pago (hasta 75 % si alcanza para una más).
  * Recompra: una cuenta quemada se recompra al día hábil siguiente con dinero de la cuenta real, siempre que la cuenta real
    quede con al menos $2,500 después de pagar los $760. Freno: si se queman TODAS las cuentas dos veces en 6 meses, no se
    recompra durante 3 meses (el bot pasa a revisión).
  * Cuenta real: perfil Ultimate por debajo de $100K y prudente desde $100K (fibfvg/proyeccion15_ultimate.ESC): escenario
    conservador (+37 % / +12.4 % al año) y base (+91.6 % / +21.9 %); y sin crecimiento (solo depósitos).
  * Meta: cuenta real >= $500K, o la cuenta real gana >= $10K al mes por sí sola (ganancia del bot, promedio de 3 meses;
    los pagos de GFT solos ya pasan de $10K al mes desde ~ago 2027, así que no cuentan para la meta). Ese día se
    decide la estrategia siguiente (goteo, activos duros, distribuir el bot).
  * Comparación: el plan anterior (sin recompra antes de 10 cuentas; con 10, Escalonado C 60/20/20).
  * 2,000 caminos re-muestreados por meses completos de la historia (ene 2024 - nov 2026), 10 años.
    python -m fibfvg.bola_nieve -> results/bola_nieve.json
"""
import json

import numpy as np
import pandas as pd

from .plan_cuentas import COSTO, INICIO, MAXC, SIZE, SPLIT, meses_historicos
from .proyeccion15_ultimate import ESC

ANIOS, CAMINOS, BASE_REAL, META, META_MES = 10, 2000, 2_500.0, 500_000.0, 10_000.0


def camino(meses, rng, gu, gp, fechas, nieve=True, modo="todo", gasto_vida=0.0):
    from .retiros import dia, pagar
    r = np.concatenate([meses[i] for i in rng.integers(0, len(meses), ANIOS * 12 + 4)])
    while len(r) < len(fechas): r = np.concatenate([r, meses[rng.integers(0, len(meses))]])
    r = r[:len(fechas)]
    cuentas = []
    def nueva(i): cuentas.append(dict(ini=i, bal=0.0, peak=0.0, pdias=0, last=fechas[i], viva=True))
    nueva(0)
    real, banco, gastos, reserva, objetivo = BASE_REAL, 0.0, 0.0, 0.0, 1
    du, dp = (1 + gu) ** (1 / 252) - 1, (1 + gp) ** (1 / 252) - 1
    ev, ingreso_mes, mes_actual, acum = [], {}, None, 0.0
    ceros, pausa_hasta, recompras_usd, pend = [], None, 0.0, 0
    primer, diez, meta = None, None, None
    anual, mensual = {}, {}        # mensual: mes -> [depósito a la cuenta real, saldo real al cierre, pagos]
    for i, f in enumerate(fechas):
        g = real * (du if real < 100_000 else dp); real += g
        ingreso_mes[f.strftime("%Y-%m")] = ingreso_mes.get(f.strftime("%Y-%m"), 0.0) + g
        pago = 0.0
        quemadas_hoy = 0
        for c in cuentas:
            if not c["viva"] or i < c["ini"]: continue
            if not dia(c, r[i] * SIZE):
                c["viva"] = False; quemadas_hoy += 1; continue
            pago += pagar(c, f, modo)                       # fibfvg/retiros.py: "todo", "fijo2000" o "colchon1000"
        vivas = sum(c["viva"] for c in cuentas)
        y = f.year
        a = anual.setdefault(y, dict(pagado=0.0, compras=0, recompras=0, quemadas=0))
        a["quemadas"] += quemadas_hoy
        if quemadas_hoy and vivas == 0:
            ceros = [x for x in ceros if (f - x).days <= 183] + [f]
            if len(ceros) >= 2: pausa_hasta = f + pd.Timedelta(days=91); ceros = []
        if pago > 0:
            a["pagado"] += pago
            if primer is None: primer = (f, pago)
            if nieve:
                dep = (1 - gasto_vida) * pago; gastos += gasto_vida * pago     # 16 dic 2026: 80 % a la cuenta real, 20 % gastos de vida
                real += dep
                mens = mensual.setdefault(f.strftime("%Y-%m"), [0.0, 0.0, 0]); mens[0] += dep; mens[2] += 1
                if objetivo < MAXC:
                    gasto = 0.5 * dep
                    n = int(gasto // COSTO)
                    if (n + 1) * COSTO <= 0.75 * dep: n += 1
                    n = min(n, MAXC - objetivo)
                    real -= n * COSTO; objetivo += n; a["compras"] += n; pend += n
            else:                                           # plan anterior
                if objetivo < MAXC:
                    gasto = 0.5 * pago; n = int(gasto // COSTO)
                    if (n + 1) * COSTO <= 0.75 * pago: n += 1
                    n = min(n, MAXC - objetivo); objetivo += n; a["compras"] += n; pend += n
                    real += pago - n * COSTO
                else:
                    pat = real + banco + reserva
                    inv, aho, gas = (0.60, 0.20, 0.20) if pat < 250_000 else (0.40, 0.30, 0.30)
                    reserva += 0.05 * inv * pago; real += 0.95 * inv * pago; banco += aho * pago; gastos += gas * pago
        # reponer hasta el objetivo: cuentas nuevas y recompras
        if i + 1 < len(fechas):
            faltan = objetivo - vivas
            for _ in range(max(faltan, 0)):
                if pend > 0:
                    pend -= 1; nueva(i + 1); continue       # cuenta nueva ya pagada con el pago de hoy
                if nieve:
                    if pausa_hasta is not None and f < pausa_hasta: break
                    if real - COSTO < BASE_REAL: break
                    real -= COSTO
                else:
                    if objetivo < MAXC or reserva < COSTO: break
                    reserva -= COSTO
                nueva(i + 1); a["recompras"] += 1; recompras_usd += COSTO
        if diez is None and sum(c["viva"] for c in cuentas) >= MAXC: diez = f
        mes = f.strftime("%Y-%m")
        mensual.setdefault(mes, [0.0, 0.0, 0])[1] = real
        if meta is None and (real >= META):
            meta = (f, "cuenta real $500K")
        if meta is None and mes != mes_actual and mes_actual is not None:
            ult = sorted(ingreso_mes)[-4:-1]
            if len(ult) == 3 and np.mean([ingreso_mes[m] for m in ult]) >= META_MES: meta = (f, "la cuenta real gana > $10K al mes")
        mes_actual = mes
        if i + 1 == len(fechas) or fechas[i + 1].year != y:
            a.update(real=real, vivas=sum(c["viva"] for c in cuentas), banco=banco, gastos=gastos)
    return dict(primer=primer, diez=diez, meta=meta, anual=anual, recompras_usd=recompras_usd, real=real, mensual=mensual)


def main():
    meses = meses_historicos()
    fechas = pd.bdate_range(INICIO, f"{INICIO.year + ANIOS}-01-04")
    out = dict(nota="hipotético; supuestos en el encabezado de fibfvg/bola_nieve.py")
    esc = {"Conservador": (ESC["Conservador"]["ult"][0], ESC["Conservador"]["prud"][0]),
           "Base": (ESC["Base"]["ult"][0], ESC["Base"]["prud"][0]), "Sin crecimiento del bot real": (0.0, 0.0)}
    P = lambda x, q: float(np.nanpercentile(x, q)) if len(x) else float("nan")
    fecha = lambda d: str((INICIO + pd.Timedelta(days=d)).date()) if d == d else "nunca"
    for nom, (gu, gp) in esc.items():
        for plan, nieve in (("bola de nieve + recompra", True), ("plan anterior", False)):
            rng = np.random.default_rng(15122026)
            R = [camino(meses, rng, gu, gp, fechas, nieve) for _ in range(CAMINOS)]
            dm = [(x["meta"][0] - INICIO).days if x["meta"] else np.nan for x in R]
            d10 = [(x["diez"] - INICIO).days if x["diez"] else np.nan for x in R]
            e = dict(meta=dict(fecha_mediana=fecha(P(dm, 50)), rapida_p10=fecha(P(dm, 10)), lenta_p90=fecha(P(dm, 90)),
                               no_llega_en_10_anios_pct=round(100 * float(np.mean(np.isnan(dm))), 1),
                               por_500k_pct=round(100 * float(np.mean([bool(x["meta"]) and x["meta"][1].startswith("cuenta") for x in R])), 1)),
                     diez_cuentas_mediana=fecha(P(d10, 50)), recompras_usd_mediana=round(P([x["recompras_usd"] for x in R], 50)),
                     anios={})
            for y in range(INICIO.year, INICIO.year + ANIOS):
                A = [x["anual"].get(y) for x in R]
                A = [a for a in A if a and "real" in a]
                e["anios"][y] = dict(pagado_gft=round(P([a["pagado"] for a in A], 50)), cuentas_vivas=round(P([a["vivas"] for a in A], 50)),
                                     cuentas_vivas_p10=round(P([a["vivas"] for a in A], 10)),
                                     cuenta_real=round(P([a["real"] for a in A], 50)), cuenta_real_p10=round(P([a["real"] for a in A], 10)),
                                     cuenta_real_p90=round(P([a["real"] for a in A], 90)), banco=round(P([a["banco"] for a in A], 50)),
                                     gastado=round(P([a["gastos"] for a in A], 50)),
                                     recompras=round(float(np.mean([a["recompras"] for a in A])), 1),
                                     quemadas=round(float(np.mean([a["quemadas"] for a in A])), 1),
                                     sin_cuentas_pct=round(100 * float(np.mean([a["vivas"] == 0 for a in A])), 1))
            out.setdefault(nom, {})[plan] = e
            print(f"\n== {nom} | {plan}: meta {e['meta']} | 10 cuentas {e['diez_cuentas_mediana']} | recompras ${e['recompras_usd_mediana']}")
            for y, v in e["anios"].items(): print("  ", y, v)
    json.dump(out, open("results/bola_nieve.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
