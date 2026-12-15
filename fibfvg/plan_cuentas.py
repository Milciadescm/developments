"""Plan 15 dic 2026: 1 cuenta GFT + cuenta real de $2,500; cada pago de GFT compra cuentas nuevas (50 % o más) y el resto va
a la cuenta real, hasta 10 cuentas. Hipotético (backtest re-muestreado), día por día.

Supuestos:
  * Bot de fondeo = Prop24 V2.02 (vela de ayer solo en el setup B, 0.75 %) + FVG a FVG (0.2 %), 1 % flotante (fibfvg/confluencias.py).
  * Cada cuenta GFT Instant Premium $100K ($760): 6 % trailing (se detiene al saldo inicial), pago cada 14 días con
    5 días rentables (>= +0.5 %), 80 % para nosotros; tras el pago el saldo vuelve a $100K. Una cuenta quemada se pierde.
  * Todas las cuentas operan el MISMO bot: mismas ganancias y pérdidas en % el mismo día (si una cae, caen juntas).
  * Primera cuenta: empieza a operar el lunes 4 ene 2027. Cada cuenta nueva empieza el día hábil siguiente al pago.
  * Reparto de cada pago mientras haya menos de 10 cuentas: 50 % a la bolsa de cuentas; si con hasta el 75 % del pago
    alcanza para una cuenta más, se usa ese 75 %; el resto a la cuenta real. Con 10 cuentas: Escalonado C (60/20/20
    inversión/ahorro/gastos; la inversión va al broker con 5 % de reserva para quemadas, que repone cuentas).
  * Cuenta real $2,500 con el perfil Ultimate: escenario conservador +37 %/año (fibfvg/proyeccion15_ultimate.ESC) y
    escenario sin crecimiento (solo depósitos), para ver qué aporta cada parte.
  * Historia re-muestreada por meses completos (ene 2024 - nov 2026), 2,000 caminos de 3 años.
    python -m fibfvg.plan_cuentas -> results/plan_cuentas.json
"""
import json
import os
import pickle

import numpy as np
import pandas as pd

from . import gft
from .gft_combo import dias

INICIO = pd.Timestamp("2027-01-04")
COSTO, MAXC, SPLIT, SIZE = 760.0, 10, 0.8, 100_000.0
CAMINOS, ANIOS = 2000, 3
CACHE = os.environ.get("PLAN_CACHE", "")


def meses_historicos():
    if CACHE and os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    from .confluencias import lista
    df = lista()
    df = df[df.sym.isin(["BTCUSD", "US500", "NAS100"]) & (df.setup.isin(["F2F", "A"]) | (df["C3 día"] == 1))].sort_values("t_in")
    ops = [dict(r) for _, r in df.iterrows() if gft.START <= r.t_in < gft.NOW]
    d, _, _ = dias(ops, {"P24": 0.0075, "F2F": 0.002})
    d.index = d.index.tz_localize(None)
    cal = pd.bdate_range(gft.START.tz_localize(None), gft.NOW.tz_localize(None) - pd.Timedelta(days=1))
    s = d.groupby(d.index).sum().reindex(cal, fill_value=0.0) / SIZE          # fracción de la cuenta por día hábil
    meses = [g.values for _, g in s.groupby(s.index.to_period("M"))]
    if CACHE: pickle.dump(meses, open(CACHE, "wb"))
    return meses


def camino(meses, rng, crec_real, fechas):
    r = np.concatenate([meses[i] for i in rng.integers(0, len(meses), ANIOS * 12 + 4)])[:len(fechas)]
    cuentas = []          # dict(ini, bal, peak, pd, last)
    def nueva(i): cuentas.append(dict(ini=i, bal=0.0, peak=0.0, pdias=0, last=fechas[i], viva=True))
    nueva(0)
    bolsa, real, banco, gastos, reserva = 0.0, 2_500.0, 0.0, 0.0, 0.0
    diario_real = (1 + crec_real) ** (1 / 252) - 1
    ev, pagos = [], []
    foto = {}
    for i, f in enumerate(fechas):
        real *= 1 + diario_real
        if i + 1 < len(fechas) and fechas[i + 1].year != f.year or (f.month == 6 and fechas[min(i + 1, len(fechas) - 1)].month == 7):
            foto[str(f.date())[:7]] = (real, bolsa)
        pago_dia = 0.0
        for c in cuentas:
            if not c["viva"] or i < c["ini"]: continue
            p = r[i] * SIZE
            c["bal"] += p; c["pdias"] += p >= 0.005 * SIZE; c["peak"] = max(c["peak"], c["bal"])
            if c["bal"] <= min(c["peak"] - 0.06 * SIZE, 0.0):
                c["viva"] = False; ev.append((f, "quemada")); continue
            if (f - c["last"]).days >= 14 and c["pdias"] >= 5 and c["bal"] > 0:
                pago_dia += SPLIT * c["bal"]; c.update(bal=0.0, peak=0.0, pdias=0, last=f)
        if pago_dia <= 0: continue
        vivas = sum(c["viva"] for c in cuentas)
        pagos.append((f, pago_dia, vivas))
        if vivas < MAXC:
            a_cuentas = 0.5 * pago_dia
            extra = (bolsa + a_cuentas) % COSTO
            if extra and bolsa + 0.75 * pago_dia >= (bolsa + a_cuentas) // COSTO * COSTO + COSTO:
                a_cuentas = (bolsa + a_cuentas) // COSTO * COSTO + COSTO - bolsa
            bolsa += a_cuentas; real += pago_dia - a_cuentas
            while bolsa >= COSTO and sum(c["viva"] for c in cuentas) < MAXC and i + 1 < len(fechas):
                bolsa -= COSTO; nueva(i + 1); ev.append((f, "compra"))
        else:
            pat = real + banco + reserva
            inv, aho, gas = (0.60, 0.20, 0.20) if pat < 250_000 else (0.40, 0.30, 0.30)
            reserva += 0.05 * inv * pago_dia; real += 0.95 * inv * pago_dia + bolsa; bolsa = 0.0
            banco += aho * pago_dia; gastos += gas * pago_dia
        while sum(c["viva"] for c in cuentas) < MAXC and reserva >= COSTO and any(not c["viva"] for c in cuentas) and i + 1 < len(fechas):
            reserva -= COSTO; nueva(i + 1); ev.append((f, "repuesta"))
    return dict(foto=foto, pagos=pagos, ev=ev, real=real, banco=banco, gastos=gastos, bolsa=bolsa, reserva=reserva,
                vivas=sum(c["viva"] for c in cuentas), cuentas=cuentas)


def main():
    meses = meses_historicos()
    fechas = pd.bdate_range(INICIO, "2030-01-04")
    out = dict(nota="hipotético; ver supuestos en el encabezado de fibfvg/plan_cuentas.py",
               historia=dict(meses=len(meses), ganancia_media_mes_pct=round(float(np.mean([m.sum() for m in meses])) * 100, 2),
                             meses_negativos=int(sum(m.sum() < 0 for m in meses))))
    hitos = [pd.Timestamp(x) for x in ("2027-06-30", "2027-12-31", "2028-12-31", "2029-12-31")]
    for nom, crec in (("Ultimate conservador +37 %/año", 0.37), ("sin crecimiento en la cuenta real", 0.0)):
        rng = np.random.default_rng(15122026)
        prim, n1, a10, quem1, filas = [], [], [], [], {h: [] for h in hitos}
        for _ in range(CAMINOS):
            rs = camino(meses, rng, crec, fechas)
            pg = rs["pagos"]
            if pg: prim.append(((pg[0][0] - INICIO).days, pg[0][1]))
            n1.append(len([p for p in pg if p[0] <= pd.Timestamp("2027-12-31")]))
            # rehacer los cortes por fecha con la lista de pagos y eventos
            for h in hitos:
                pagado = sum(p[1] for p in pg if p[0] <= h)
                compras = sum(1 for e in rs["ev"] if e[0] <= h and e[1] in ("compra", "repuesta"))
                quem = sum(1 for e in rs["ev"] if e[0] <= h and e[1] == "quemada")
                fr = rs["foto"].get(str(h.date())[:7], (np.nan, np.nan))
                filas[h].append((pagado, 1 + compras - quem, quem, fr[0], fr[1]))
            t10 = next((p[0] for p in pg if p[2] >= MAXC), None)
            a10.append((t10 - INICIO).days / 30.44 if t10 is not None else np.nan)
            quem1.append(any(e[1] == "quemada" for e in rs["ev"] if e[0] <= pd.Timestamp("2027-12-31")))
            filas.setdefault("final", []).append((rs["real"], rs["banco"], rs["gastos"]))
        P = lambda x, q: float(np.nanpercentile(x, q))
        d0 = [p[0] for p in prim]; m0 = [p[1] for p in prim]
        e = dict(
            primer_pago=dict(sin_pago_en_3_anios_pct=round(100 * (1 - len(prim) / CAMINOS), 1),
                             dias_mediana=round(P(d0, 50)), fecha_mediana=str((INICIO + pd.Timedelta(days=P(d0, 50))).date()),
                             fecha_rapida_p10=str((INICIO + pd.Timedelta(days=P(d0, 10))).date()),
                             fecha_lenta_p90=str((INICIO + pd.Timedelta(days=P(d0, 90))).date()),
                             monto_mediana=round(P(m0, 50)), monto_p10=round(P(m0, 10)), monto_p90=round(P(m0, 90))),
            pagos_en_2027_mediana=int(P(n1, 50)),
            meses_hasta_10_cuentas=dict(mediana=round(P(a10, 50), 1), p10=round(P(a10, 10), 1), p90=round(P(a10, 90), 1),
                                        nunca_en_3_anios_pct=round(100 * float(np.mean(np.isnan(a10))), 1)),
            alguna_quemada_en_2027_pct=round(100 * float(np.mean(quem1)), 1), cortes={})
        for h in hitos:
            x = np.array(filas[h])
            e["cortes"][str(h.date())] = dict(pagado_total_mediana=round(P(x[:, 0], 50)), pagado_p10=round(P(x[:, 0], 10)),
                                              pagado_p90=round(P(x[:, 0], 90)), cuentas_vivas_mediana=round(P(x[:, 1], 50)),
                                              cuentas_p10=round(P(x[:, 1], 10)), cuentas_p90=round(P(x[:, 1], 90)),
                                              cuenta_real_mediana=round(P(x[:, 3], 50)), cuenta_real_p10=round(P(x[:, 3], 10)),
                                              cuenta_real_p90=round(P(x[:, 3], 90)), bolsa_cuentas_mediana=round(P(x[:, 4], 50)),
                                              todas_quemadas_pct=round(100 * float(np.mean(x[:, 1] <= 0)), 1),
                                              quemadas_media=round(float(np.mean(x[:, 2])), 1))
        f = np.array(filas["final"])
        e["fin_2029"] = dict(cuenta_real_mediana=round(P(f[:, 0], 50)), cuenta_real_p10=round(P(f[:, 0], 10)),
                             banco_mediana=round(P(f[:, 1], 50)), gastos_mediana=round(P(f[:, 2], 50)))
        out[nom] = e
        print("\n==", nom); print(json.dumps(e, indent=1, ensure_ascii=False))
    # un camino típico (la historia real en orden, desde ene 2024) para mostrar la secuencia de pagos
    rs = camino(meses, type("R", (), {"integers": staticmethod(lambda a, b, n: np.arange(n) % len(meses))})(), 0.37, fechas)
    sec, cuentas = [], 1
    for f, p, v in rs["pagos"][:40]:
        sec.append(dict(fecha=str(f.date()), pago=round(p), cuentas_vivas=v))
    out["historia_en_orden"] = dict(nota="la historia real ene 2024 - nov 2026 repetida en orden, empezando el 4 ene 2027",
                                    pagos=sec, compras=[str(e[0].date()) for e in rs["ev"] if e[1] == "compra"],
                                    quemadas=[str(e[0].date()) for e in rs["ev"] if e[1] == "quemada"])
    print(json.dumps(out["historia_en_orden"], indent=0, ensure_ascii=False)[:3000])
    json.dump(out, open("results/plan_cuentas.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
