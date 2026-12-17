"""Curvas para la página del proyecto (16 dic 2026). Hipotético: backtest, no resultados en vivo.

Toma los presets ganadores y guarda las series en results/curvas.json para fibfvg/pdf_web.py:
  - Cuenta GFT $100K, preset P6 (Prop24 S&P + Nasdaq 0.75 % sin setup B en Nasdaq + FVG a FVG 0.2 %, tope compartido del 1 %),
    desde 2017 (Nasdaq H1 de MT5; S&P y FVG a FVG desde sep 2022):
    saldo diario si nunca se retirara, pagos acumulados (80 %, cada 14 días), pips por mercado.
  - Cuenta real desde $2,500, nov 2022 - dic 2026: perfil Ultimate sin BTC en el Bot 24 h + FVG a FVG 1 % y perfil prudente
    (1 % + 1.5 % + FVG a FVG 0.5 %). Saldo al cierre de cada mes.
  - BSL BTC desde 2018 (la única pieza con 8 años de datos intradía): pips acumulados.
    python -m fibfvg.curvas <carpeta armada por fibfvg.largo>
"""
import json
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INI_GFT = pd.Timestamp("2022-11-01", tz="UTC")
INI_LARGO = pd.Timestamp("2017-01-01", tz="UTC")
FIN = pd.Timestamp("2026-12-05", tz="UTC")


def mensual(mes, ini, fin, start):
    idx = pd.period_range(ini.tz_localize(None), fin.tz_localize(None), freq="M").astype(str)
    s = pd.Series(mes).reindex(idx).ffill().fillna(start)
    return {k: round(float(v)) for k, v in s.items()}


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar(str(INI_LARGO.date()), str(FIN.date()))
    from . import completo, completo_real, gft
    from . import ultimate_real as U
    from .config import SYMBOLS
    from .gft_combo import dias
    from .pips import PIP
    out = dict(nota="hipotético (backtest); 1R = 100 pips; ver encabezado de fibfvg/curvas.py")

    # 1) cuenta GFT, preset P2
    df = completo.construir()
    h = df[(df.sym != "BTCUSD") & ~((df.setup == "B") & (df.sym == "NAS100")) & (df.t_in >= INI_GFT)]   # todas las piezas
    ini = h.t_in.min().floor("D")
    d, tom, salt = dias([dict(r) for _, r in h.iterrows()], {"P24": 0.0075, "F2F": 0.002}, cap=0.01)
    T = pd.DataFrame(tom)
    dd_ = d.copy(); dd_.index = dd_.index.tz_localize(None)
    dd_ = dd_.groupby(dd_.index.normalize()).sum()
    # 16 dic 2026: pagos con la regla del colchón de $1,000 (fibfvg/retiros.py), sobre días hábiles
    from .retiros import una_cuenta
    cal = pd.bdate_range(ini.tz_convert(None).normalize(), FIN.tz_convert(None) - pd.Timedelta(days=1))
    sr = dd_.reindex(cal, fill_value=0.0)
    u = una_cuenta(sr, "colchon1000", cal[0]); u22 = una_cuenta(sr, "colchon1000", INI_GFT.tz_convert(None))
    acc = dict(list=u["pagos"], paid=u["total"], payouts=u["n"], breach=u["quemada"])
    acc22 = dict(paid=u22["total"], payouts=u22["n"])
    eq = 100_000 + dd_.cumsum()
    pagos = pd.Series({pd.Timestamp(f): m for f, m in acc["list"]}).sort_index()
    caida = float(((eq.cummax() - eq) / 100_000).max() * 100)
    T["anio"] = T.t_in.dt.year
    out["gft"] = dict(
        saldo={str(k.date()): round(float(v)) for k, v in eq.items()},
        pagos_acumulados={str(k.date()): int(v) for k, v in pagos.cumsum().items()},
        pagos_lista=[(f, int(m)) for f, m in acc["list"]],
        desde=str(ini.date()), pagado_desde_nov_2022=acc22["paid"], pagos_desde_nov_2022=acc22["payouts"],
        R_por_op_desde_nov_2022=round(float(T[T.t_in >= INI_GFT].R.mean()), 3), ops_desde_nov_2022=int((T.t_in >= INI_GFT).sum()),
        total_pagado=acc["paid"], pagos=acc["payouts"], quemada=acc["breach"], saltadas_por_tope=salt,
        peor_caida_pct=round(caida, 2), operaciones=len(T), R_por_op=round(float(T.R.mean()), 3),
        aciertos_pct=round(float((T.R > 0).mean() * 100)),
        pips={s: {str(k.date()): round(float(v)) for k, v in T[T.sym == s].set_index("t_in").pips.cumsum().items()}
              for s in ("NAS100", "US500")},
        por_anio={int(y): dict(ops=len(g), R=round(float(g.R.sum()), 1),
                               pips={s: round(float(g[g.sym == s].pips.sum())) for s in ("NAS100", "US500")})
                  for y, g in T.groupby("anio")})
    print("GFT", {k: v for k, v in out["gft"].items() if k not in ("saldo", "pagos_acumulados", "pips")})

    # 2) cuenta real desde $2,500
    ops2, base, sin_btc, con_f2f = completo_real.construir()
    perfiles = {
        "Ultimate sin BTC en B24 + F2F 1 %": (con_f2f, (dict(B24=4, BSLbtc=4.5, ORIoro=1.0, AMDoro=0.5, F2F=1.0), True, False)),
        "Prudente + F2F 0.5 %": (con_f2f, (dict(B24=1, BSLbtc=1.5, F2F=0.5), False, False)),
    }
    U.INI = INI_GFT
    out["real"] = {}
    for nom, (o, cfg) in perfiles.items():
        oo = [x for x in o if INI_GFT <= x[0] < FIN]
        b, dd, mes, n = U.jugar(oo, cfg)
        st = U.medir(oo, cfg, mc=False)
        out["real"][nom] = dict(saldo_mes=mensual(mes, INI_GFT, FIN, U.START), final=st["final"], anual_pct=st["anual_pct"],
                                caida_pct=st["caida_pct"], operaciones=st["operaciones"], t_meses=st["t_meses"],
                                mitad1_anual_pct=st["mitad1_anual_pct"], mitad2_anual_pct=st["mitad2_anual_pct"])
        print(nom, {k: v for k, v in out["real"][nom].items() if k != "saldo_mes"})

    # 3) BSL BTC desde 2018 (pips)
    g = sorted([x for x in ops2 if x[1] == "BSLbtc" and x[0] < FIN], key=lambda x: x[0])
    stop = np.array([x[3] / (PIP["BTCUSD"] * SYMBOLS["BTCUSD"].contract * 0.01) for x in g])
    pips = np.array([x[2] for x in g]) * stop
    r = np.array([x[2] for x in g])
    out["bsl_btc"] = dict(desde=str(g[0][0].date()), operaciones=len(g), R_por_op=round(float(r.mean()), 3),
                          t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2),
                          stop_pips_mediana=round(float(np.median(stop))), pips_por_op=round(float(pips.mean())),
                          pips={str(x[0].date()): round(float(v)) for x, v in zip(g, np.cumsum(pips))},
                          por_anio={int(y): round(float(pips[[x[0].year == y for x in g]].sum()))
                                    for y in sorted({x[0].year for x in g})})
    print("BSL", {k: v for k, v in out["bsl_btc"].items() if k != "pips"})
    json.dump(out, open(os.path.join(REPO, "results/curvas.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
