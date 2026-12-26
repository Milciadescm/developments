"""Cuenta real con inyecciones de capital de las cuentas GFT, año por año (16 dic 2026). Hipotético.

No muestra acumulados: para cada año da el saldo al empezar, la inyección NETA del año (80 % de los retiros GFT menos la compra
y recompra de cuentas de $760), la ganancia o pérdida del bot en ese año, el saldo al cerrar, el rendimiento del bot en % (sin
contar inyecciones) y la peor caída del año.

Reglas: retiro con colchón de $1,000 (fibfvg/retiros.py), 80 % a la cuenta real / 20 % gastos de vida, compra de cuentas hasta 10
y recompra (fibfvg/bola_nieve.camino), preset GFT P6 (data/largo/meses_P6.pkl).
Cuenta real: rendimientos mensuales reales del backtest nov 2022 - dic 2026 (fibfvg/ultimate_real.jugar sobre $100,000 para que
el redondeo de lotes no pese), re-muestreados al azar mes por mes:
  ultimate  : Ultimate sin BTC en el Bot 24 h + FVG a FVG 1 % siempre (lo que pidió el usuario para crecer más rápido)
  regla     : Ultimate por debajo de $100K y prudente + FVG a FVG 0.5 % desde $100K (regla actual de CLAUDE.md)
  estres_0  : el bot no gana nada (solo inyecciones)
  estres_20 : el bot pierde 20 % cada año
1,000 caminos 2027-2041; se eligen caminos completos (coherentes año a año) por el saldo de 2041: peor de todos, 5 %, mediana,
95 % y mejor de todos. Además, la historia nov 2022 - dic 2026 con Ultimate siempre.
    python -m fibfvg.inyecciones <carpeta armada por fibfvg.largo> -> results/inyecciones.json
"""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INI_GFT = pd.Timestamp("2022-11-01", tz="UTC")
FIN = pd.Timestamp("2026-12-05", tz="UTC")
CAMINOS = 1000
ULT = (dict(B24=4, BSLbtc=4.5, ORIoro=1.0, AMDoro=0.5, F2F=1.0), True, False)
APR = (dict(BSLbtc=4.5, AMDoro=0.5, F2F=1.0), True, False)   # Ultimate C: solo piezas aprobadas (cuenta real desde el 26 dic 2026)
PRU = (dict(B24=1, BSLbtc=1.5, F2F=0.5), False, False)
MED = (dict(B24=2, BSLbtc=2.25, ORIoro=0.5, AMDoro=0.25, F2F=1.0), True, False)   # mitad del riesgo del Ultimate (17 dic 2026)


CAIDA = {}


def cfg_nombre(cfg):
    return {id(ULT): "ultimate", id(PRU): "prudente", id(MED): "media", id(APR): "aprobadas"}.get(id(cfg), "?")


def rend_mensuales(U, ops, cfg):
    b, dd, mes, n = U.jugar(ops, cfg, start=100_000)
    CAIDA[cfg_nombre(cfg)] = dd
    idx = pd.period_range("2022-11", "2026-11", freq="M").astype(str)
    s = pd.Series(mes).reindex(idx).ffill().fillna(100_000)
    return (s / s.shift(1).fillna(100_000) - 1).values


def anual(meses, saldo, iny, rb):
    """meses: lista 'YYYY-MM'; saldo: saldo al cierre de cada mes; iny: inyección neta del mes; rb: rendimiento del bot del mes."""
    out, ini = {}, 2_500.0
    df = pd.DataFrame(dict(m=meses, s=saldo, i=iny, r=rb)); df["y"] = df.m.str[:4].astype(int)
    for y, g in df.groupby("y"):
        idx = np.cumprod(1 + g.r.values); dd = float(np.max(1 - idx / np.maximum.accumulate(np.r_[1.0, idx])[1:])) if len(idx) else 0.0
        fin = float(g.s.values[-1]); inyy = float(g.i.sum())
        out[int(y)] = dict(saldo_inicio=round(ini), inyeccion_neta=round(inyy), ganancia_bot=round(fin - ini - inyy), saldo_fin=round(fin),
                           rend_bot_pct=round(100 * (float(idx[-1]) - 1), 1), peor_caida_pct=round(100 * dd, 1),
                           crecimiento_total_pct=round(100 * (fin / ini - 1), 1) if ini > 0 else None)
        ini = fin
    return out


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar("2017-01-01", str(FIN.date()))
    from . import bola_nieve as B
    from . import completo, completo_real, retiros
    from . import ultimate_real as U
    from .gft_combo import dias
    from .plan_cuentas import INICIO
    ops2, base, sin_btc, con_f2f = completo_real.construir()
    oo = [o for o in con_f2f if INI_GFT <= o[0] < FIN]
    R = {"ultimate": rend_mensuales(U, oo, ULT), "prudente": rend_mensuales(U, oo, PRU), "media": rend_mensuales(U, oo, MED)}
    out = dict(nota="hipotético; ver encabezado de fibfvg/inyecciones.py",
               rend_mensual_hist={k: dict(media_pct=round(100 * float(v.mean()), 2), peor_mes_pct=round(100 * float(v.min()), 1),
                                          mejor_mes_pct=round(100 * float(v.max()), 1), meses_negativos=int((v < 0).sum()), meses=len(v),
                                          anual_pct=round(100 * (float(np.prod(1 + v)) ** (12 / len(v)) - 1), 1),
                                          caida_backtest_pct=round(100 * float(CAIDA.get(k, 0)) if CAIDA.get(k, 0) < 1 else float(CAIDA.get(k, 0)), 1))
                                 for k, v in R.items()})
    print(out["rend_mensual_hist"])
    # historia nov 2022 - dic 2026 con Ultimate siempre (inyecciones reales del backtest GFT P6)
    df = completo.construir()
    h = df[(df.sym != "BTCUSD") & ~((df.setup == "B") & (df.sym == "NAS100")) & (df.t_in >= INI_GFT)]
    d, tom, salt = dias([dict(r) for _, r in h.iterrows()], {"P24": 0.0075, "F2F": 0.002}, cap=0.01)
    d = d.copy(); d.index = d.index.tz_localize(None).normalize(); d = d.groupby(level=0).sum()
    cal = pd.bdate_range(h.t_in.min().tz_convert(None).normalize(), FIN.tz_convert(None) - pd.Timedelta(days=1))
    serie = d.reindex(cal, fill_value=0.0)
    out["historia"] = {}
    for nom, cu, cp in (("Ultimate siempre", ULT, ULT), ("Regla actual (prudente desde $100K)", ULT, PRU)):
        r = retiros.bola(serie, oo, "colchon1000", cu, cp, 0.20)
        sin = retiros.bola(serie, oo, "colchon1000", (dict(), False, False), (dict(), False, False), 0.20)
        hist, ini = {}, 2_500.0
        for y, a in r["anual"].items():
            s0 = sin["anual"][y]; prev = sin["anual"].get(y - 1, {}).get("real", 2_500)
            iny = s0["real"] - prev                                   # inyección neta = cambio de la cuenta sin bot
            hist[y] = dict(retiros_gft=a["pagado"], gastos_vida=a["gastos_vida"], cuentas=a["vivas"], saldo_inicio=round(ini),
                           inyeccion_neta=round(iny), ganancia_bot=round(a["real"] - ini - iny), saldo_fin=a["real"],
                           rend_bot_pct=round(100 * (a["real"] - ini - iny) / max(ini + iny / 2, 1), 1))
            ini = a["real"]
        out["historia"][nom] = hist
        print("\nHISTORIA", nom); [print("  ", y, v) for y, v in hist.items()]
    # proyección 2027-2041: inyecciones netas de 1,000 caminos de GFT + rendimiento mensual re-muestreado
    meses_gft = pickle.load(open(os.path.join(REPO, "data/largo/meses_P6.pkl"), "rb"))
    fechas = pd.bdate_range(INICIO, "2042-01-05"); B.ANIOS = 15
    rng = np.random.default_rng(20261216)
    lista = list(pd.period_range("2027-01", "2041-12", freq="M").astype(str))
    caminos = []
    for p in range(CAMINOS):
        x = B.camino(meses_gft, rng, 0.0, 0.0, fechas, True, "colchon1000", 0.20)
        real = [x["mensual"].get(m, [0, np.nan, 0])[1] for m in lista]
        real = pd.Series(real).ffill().fillna(2_500).values
        iny = np.diff(np.r_[2_500.0, real])
        ret_idx = rng.integers(0, len(R["ultimate"]), len(lista))
        caminos.append(dict(iny=iny, ret_idx=ret_idx, pagado={y: a["pagado"] for y, a in x["anual"].items()},
                            quemadas=sum(a["quemadas"] for a in x["anual"].values())))
    out["escenarios"] = {}
    perfiles = {"ultimate": lambda c, b: R["ultimate"][c["ret_idx"]],
                "regla": None,
                "media": None,          # mitad del Ultimate por debajo de $100K, prudente desde $100K
                "prudente": lambda c, b: R["prudente"][c["ret_idx"]],
                "estres_0": lambda c, b: np.zeros(len(lista)),
                "estres_20": lambda c, b: np.full(len(lista), 0.8 ** (1 / 12) - 1)}
    for nom in perfiles:
        res = []
        for c in caminos:
            b, sal, rb = 2_500.0, [], []
            for k in range(len(lista)):
                if nom == "regla": r = (R["ultimate"] if b < 100_000 else R["prudente"])[c["ret_idx"][k]]
                elif nom == "media": r = (R["media"] if b < 100_000 else R["prudente"])[c["ret_idx"][k]]
                else: r = perfiles[nom](c, b)[k]
                b = max(b * (1 + r) + c["iny"][k], 0.0); sal.append(b); rb.append(r)
            res.append((sal, rb))
        fin = np.array([s[-1] for s, _ in res]); orden = np.argsort(fin)
        elegidos = {"peor de todos": orden[0], "peor 5 %": orden[int(0.05 * CAMINOS)], "mediana": orden[CAMINOS // 2],
                    "mejor 5 %": orden[int(0.95 * CAMINOS)], "mejor de todos": orden[-1]}
        out["escenarios"][nom] = {}
        for et, i in elegidos.items():
            sal, rb = res[i]
            a = anual(lista, sal, caminos[i]["iny"], rb)
            for y in a: a[y]["retiros_gft"] = round(caminos[i]["pagado"].get(y, 0)); a[y]["gastos_vida"] = round(0.2 * caminos[i]["pagado"].get(y, 0))
            out["escenarios"][nom][et] = dict(anios=a, cuentas_quemadas=caminos[i]["quemadas"])
        # peor caída del bot (sin contar inyecciones) en cada camino, 2027-2033
        n33 = lista.index("2033-12") + 1
        cai = []
        for _, rb in res:
            idx = np.cumprod(1 + np.array(rb[:n33])); cai.append(float(np.max(1 - idx / np.maximum.accumulate(np.r_[1.0, idx])[1:])))
        cai = 100 * np.array(cai)
        out["escenarios"][nom]["caida_bot_2027_2033"] = {q: round(float(np.percentile(cai, q)), 1) for q in (50, 95, 100)}
        out["escenarios"][nom]["prob_caida_mayor_20_pct"] = round(100 * float((cai > 20).mean()), 1)
        y33 = np.array([s[lista.index("2033-12")] for s, _ in res])
        out["escenarios"][nom]["percentiles_2033"] = {q: round(float(np.percentile(y33, q))) for q in (0, 5, 50, 95, 100)}
        out["escenarios"][nom]["percentiles_2041"] = {q: round(float(np.percentile(fin, q))) for q in (0, 5, 50, 95, 100)}
        print("\n==", nom, out["escenarios"][nom]["percentiles_2033"], out["escenarios"][nom]["percentiles_2041"], out["escenarios"][nom]["caida_bot_2027_2033"], out["escenarios"][nom]["prob_caida_mayor_20_pct"])
    json.dump(out, open(os.path.join(REPO, "results/inyecciones.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
