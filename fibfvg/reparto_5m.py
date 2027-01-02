"""Reparto de la cuenta real al llegar a $5M (16 dic 2026). Hipotético (backtest nov 2022 - dic 2026, saldos de fin de mes).

Cinco cuentas de $1M sin rebalanceo (cada una sigue su propio perfil); se mide el total. Perfiles de fibfvg/ruina.py.
    python -m fibfvg.reparto_5m <carpeta largo3> -> results/reparto_5m.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(carpeta):
    from .inyecciones import INI_GFT, FIN
    from .ruina import PERFILES
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar("2017-01-01", str(FIN.date()))
    from . import completo_real
    from . import ultimate_real as U
    _, _, _, con_f2f = completo_real.construir()
    oo = [o for o in con_f2f if INI_GFT <= o[0] < FIN]
    idx = pd.period_range("2022-11", "2026-11", freq="M").astype(str)
    S = {}
    for k in ("Ultimate", "Prudente con freno"):
        b, dd, mes, n = U.jugar(oo, PERFILES[k], start=1_000_000)
        S[k] = pd.Series(mes).reindex(idx).ffill().fillna(1_000_000)
    S["Banco (0 %)"] = pd.Series(1_000_000.0, index=idx)
    mezclas = {"5 Ultimate": {"Ultimate": 5}, "4 Ultimate + 1 banco": {"Ultimate": 4, "Banco (0 %)": 1},
               "3 Ultimate + 2 Prudente con freno": {"Ultimate": 3, "Prudente con freno": 2},
               "3 Ultimate + 1 Prudente con freno + 1 banco": {"Ultimate": 3, "Prudente con freno": 1, "Banco (0 %)": 1},
               "2 Ultimate + 2 Prudente con freno + 1 banco": {"Ultimate": 2, "Prudente con freno": 2, "Banco (0 %)": 1},
               "5 Prudente con freno": {"Prudente con freno": 5}}
    anios = len(idx) / 12; out = {}
    for nom, w in mezclas.items():
        t = sum(S[k] * v for k, v in w.items()); t = pd.concat([pd.Series([5_000_000.0]), t.reset_index(drop=True)])
        dd = float((1 - t / t.cummax()).max()); r = t.pct_change().dropna()
        out[nom] = dict(anual_pct=round(100 * ((t.iloc[-1] / 5e6) ** (1 / anios) - 1), 1), caida_pct=round(100 * dd, 1),
                        peor_mes_pct=round(100 * float(r.min()), 1), peor_mes_usd=round(float((t.diff()).min())))
        print(nom, out[nom], flush=True)
        # con tope: cada cuenta que opera vuelve a $1M a fin de mes; lo que pasa de $1M va al banco (y lo que falta no se repone)
        R = {k: (S[k] / S[k].shift(1).fillna(1_000_000) - 1).values for k in S}
        cuentas = [k for k, v in w.items() for _ in range(v)]
        bal = [1_000_000.0 if k != "Banco (0 %)" else 0.0 for k in cuentas]; banco = 1_000_000.0 * w.get("Banco (0 %)", 0)
        tot = [5_000_000.0]; ganado = []
        for m in range(len(idx)):
            g = 0.0
            for i, k in enumerate(cuentas):
                if k == "Banco (0 %)": continue
                nb = bal[i] * (1 + R[k][m]); g += nb - bal[i]; bal[i] = nb
                if bal[i] > 1_000_000: banco += bal[i] - 1_000_000; bal[i] = 1_000_000.0
            tot.append(sum(bal) + banco); ganado.append(g)
        t2 = pd.Series(tot); dd2 = float((1 - t2 / t2.cummax()).max())
        out[nom]["con_tope_1M"] = dict(final=round(float(t2.iloc[-1])), ganancia_media_mes=round(float(np.mean(ganado))),
                                       peor_mes_usd=round(float(min(ganado))), caida_pct=round(100 * dd2, 1),
                                       banco_final=round(banco))
        print("   con tope $1M:", out[nom]["con_tope_1M"], flush=True)
    json.dump(dict(nota="hipotético; saldos de fin de mes; ver encabezado", res=out), open(os.path.join(REPO, "results/reparto_5m.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1])
