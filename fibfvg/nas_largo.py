"""Nasdaq 100 desde 2017 con el H1 de MT5 (16 dic 2026). Hipotético.

Datos: export MT5 de IC USTEC H1 (horario desde feb 2016, diario desde 2012) -> fibfvg/largo.py. El S&P 500 y el FVG a FVG
siguen desde sep 2022 (no hay H1 ni M15 más antiguo). Mide:
  * piezas Prop24 A y B en Nasdaq 2017-2026 (R, pips, t, mitades);
  * cuenta GFT $100K con el preset P2 (Prop24 0.75 % + F2F 0.2 %, tope 1 %) desde ene 2017: antes de sep 2022 solo opera el
    Prop24 en Nasdaq; pagos, peor caída, ventanas de 12 meses y los 4 controles.
    python -m fibfvg.nas_largo <carpeta armada por fibfvg.largo>  -> results/nas_largo.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INI = pd.Timestamp("2017-01-01", tz="UTC")
FIN = pd.Timestamp("2026-12-05", tz="UTC")


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar(str(INI.date()), str(FIN.date()))
    from . import completo, gft
    from .completo import stats
    from .gft_combo import dias
    df = completo.construir()
    df = df[(df.sym != "BTCUSD") & (df.t_in >= INI)]
    out = dict(nota="hipotético; ver encabezado", piezas={}, presets={})
    for (est, setup, sym), g in df.groupby(["est", "setup", "sym"]):
        out["piezas"][f"{est} {setup} {sym}"] = stats(g)
    p24n = df[(df.est == "P24") & (df.sym == "NAS100")]
    out["piezas"]["P24 A+B NAS100"] = stats(p24n)
    out["piezas"]["P24 A+B NAS100 2017-ago 2022"] = stats(p24n[p24n.t_in < "2022-09-01"])
    for k, v in out["piezas"].items(): print(k, v)
    presets = {"P2 completo desde 2017": df, "Solo Prop24 Nasdaq": p24n,
               "P2 desde nov 2022 (referencia)": df[df.t_in >= "2022-11-01"],
               "Sin setup B desde 2017": df[df.setup != "B"],
               "Sin setup B desde nov 2022": df[(df.setup != "B") & (df.t_in >= "2022-11-01")],
               "Sin setup B en Nasdaq desde 2017": df[~((df.setup == "B") & (df.sym == "NAS100"))],
               "Sin setup B en Nasdaq desde nov 2022": df[~((df.setup == "B") & (df.sym == "NAS100")) & (df.t_in >= "2022-11-01")]}
    for nom, h in presets.items():
        ini = h.t_in.min().floor("D")
        d, tom, salt = dias([dict(r) for _, r in h.iterrows()], {"P24": 0.0075, "F2F": 0.002}, cap=0.01)
        T = pd.DataFrame(tom)
        full = gft.account(d, 0.8, 5, None, 0.06, True, start=ini, end=FIN)
        starts = pd.date_range(ini.tz_convert(None).normalize() + pd.offsets.MonthBegin(1), FIN.tz_convert(None) - pd.Timedelta(days=365), freq="MS").tz_localize("UTC")
        w = [gft.account(d, 0.8, 5, None, 0.06, True, start=s, end=s + pd.Timedelta(days=365)) for s in starts]
        eq = d.cumsum(); dd = float((eq.cummax() - eq).max() / 1000)
        st = stats(T); meses = (FIN - ini).days / 30.44
        c = dict(R_mayor_046=bool(st["R"] > 0.46), mitades_regla=bool(st["antes_2025_08_19"] > 0 and st["despues"] > 0),
                 mitades_serie=bool(st["mitad1"] > 0 and st["mitad2"] > 0), t_2=bool(st["t"] >= 2), caida_5=bool(dd < 5))
        out["presets"][nom] = dict(
            operaciones=st, controles=c, pasa_los_4=bool(c["R_mayor_046"] and c["mitades_regla"] and c["t_2"] and c["caida_5"]),
            gft=dict(desde=str(ini.date()), total_pagado=full["paid"], por_mes=round(full["paid"] / meses), pagos=full["payouts"],
                     quemada=full["breach"], mediana_12m=int(np.median([x["paid"] for x in w])), peor_12m=min(x["paid"] for x in w),
                     quemadas_12m=f"{sum(bool(x['breach']) for x in w)} de {len(w)}", peor_caida_pct=round(dd, 2)),
            por_anio={int(y): dict(ops=len(g), R=round(float(g.R.sum()), 1),
                                   pips={s: round(float(g[g.sym == s].pips.sum())) for s in ("NAS100", "US500") if (g.sym == s).any()})
                      for y, g in T.groupby(T.t_in.dt.year)},
            pagos_por_anio={y: sum(m for f, m in full["list"] if f[:4] == y) for y in sorted({f[:4] for f, _ in full["list"]})})
        print("\n==", nom, json.dumps(out["presets"][nom], ensure_ascii=False))
    json.dump(out, open(os.path.join(REPO, "results/nas_largo.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
