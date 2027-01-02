"""Cuenta real solo con las dos piezas que siguen pasando (26 dic 2026): BSL BTC 4.5 % + AMD oro 0.5 % (oro desde $5K). Hipotético.

El FVG a FVG salió: fibfvg/ciclo.py descartaba las velas M15 que tocan la entrada y el stop a la vez (eran pérdidas).
Proyección 2027-2031 desde $2,500 sin depósitos: 5,000 caminos con operaciones re-muestreadas (número al mes por Poisson).
    python -m fibfvg.oro_btc <carpeta de fibfvg.largo> -> results/oro_btc.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = (dict(BSLbtc=4.5, AMDoro=0.5), True, False)
U_ = lambda x: pd.Timestamp(x, tz="UTC")


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar("2018-01-01", "2026-12-05")
    from . import ultimate_real as U
    from .v2_eval import step
    ops = [o for o in U.todas() if o[1] in CFG[0]]
    out = dict(nota="hipotético; ver encabezado", historia={}, proyeccion={})
    for nom, w, d0 in (("ORO+BTC desde nov 2022, $2,500", CFG[0], "2022-11-01"), ("BTC desde ene 2025, $100,000", dict(BSLbtc=4.5), "2025-01-01")):
        ini = 2_500 if "2,500" in nom else 100_000
        b, dd, mes, n = U.jugar([o for o in ops if o[0] >= U_(d0)], (w, True, False), ini)
        anio = {}
        for m, v in sorted(mes.items()): anio[m[:4]] = round(v)
        out["historia"][nom] = dict(final=round(b), caida_pct=round(100 * dd, 1), n=n, fin_de_anio=anio)
    rng = np.random.default_rng(26)
    for nom, d0btc in (("base: BTC como en nov 2022-2026", "2022-11-01"), ("prudente: BTC como en 2018-2026", "2018-01-01")):
        g = {}
        for k, d0 in (("BSLbtc", d0btc), ("AMDoro", "2022-11-01")):
            v = [o for o in ops if o[1] == k and o[0] >= U_(d0)]
            g[k] = (v, len(v) / ((U_("2026-12-05") - U_(d0)).days / 30.44))
        B, D = [], []
        for _ in range(5000):
            b, s, pk, dd, f = 2_500.0, dict(losses=0, peak=2_500.0), 2_500.0, 0.0, []
            for m in range(60):
                lote = [v[i] for v, lam in g.values() for i in rng.integers(len(v), size=rng.poisson(lam))]
                rng.shuffle(lote)
                for _, k, r, mr, cx in lote:
                    x = U.riesgo(CFG[0], k, int(float(cx)), b, s, True, False)
                    if x == 0: continue
                    s["peak"] = max(s["peak"], b); b = step(b, float(r), float(mr), x, s); pk = max(pk, b); dd = max(dd, 1 - b / pk)
                if m % 12 == 11: f.append(b)
            B.append(f); D.append(dd)
        B = np.array(B)
        out["proyeccion"][nom] = dict({2027 + i: {q: round(float(np.percentile(B[:, i], q))) for q in (5, 50, 95)} for i in range(5)},
                                      caida_mediana_pct=round(100 * float(np.median(D)), 1), caida_95_pct=round(100 * float(np.percentile(D, 95)), 1),
                                      termina_bajo_2500_pct=round(100 * float((B[:, 4] < 2500).mean()), 1))
    print(json.dumps(out, indent=1, ensure_ascii=False))
    json.dump(out, open(os.path.join(REPO, "results/oro_btc.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1])
