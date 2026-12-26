"""Ultimate C solo con las piezas que pasan los controles (26 dic 2026). Hipotético.

Compara, con el mismo motor y los mismos datos (completo_real.construir), el Ultimate completo contra el que deja fuera las
piezas que no pasan (Bot 24 h US500/NAS100 y Origen oro). Los pesos de las piezas que quedan NO se suben.
    python -m fibfvg.solo_aprobadas <carpeta armada por fibfvg.largo> -> results/solo_aprobadas.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar("2018-01-01", "2026-12-05")
    from . import ultimate_real as U
    from .completo_real import REGLA, construir
    ops = construir()[3]
    full = (dict(B24=4, BSLbtc=4.5, ORIoro=1.0, AMDoro=0.5, F2F=1.0), True, False)
    solo = (dict(BSLbtc=4.5, AMDoro=0.5, F2F=1.0), True, False)
    out = dict(nota="hipotético; las piezas se eligieron con estos mismos datos (sesgo de selección)", cuenta={}, controles={})
    for ven, ini in (("nov 2022-2026", "2022-11-01"), ("2018-2026", "2018-01-01")):
        U.INI = pd.Timestamp(ini, tz="UTC")
        oo = [o for o in ops if o[0] >= U.INI]
        for nom, cfg in (("completo", full), ("solo aprobadas", solo)):
            r = U.medir(oo, cfg); out["cuenta"][f"{nom} | {ven}"] = r
            x = [o for o in oo if cfg[0].get(o[1], 0) > 0]; v = np.array([o[2] for o in x]); a = np.array([o[0] < REGLA for o in x])
            c = dict(n=len(v), R=round(float(v.mean()), 3), t=round(float(v.mean() / v.std(ddof=1) * np.sqrt(len(v))), 2),
                     antes=round(float(v[a].mean()), 3), despues=round(float(v[~a].mean()), 3))
            out["controles"][f"{nom} | {ven}"] = c
            print(nom, ven, c, json.dumps(r, ensure_ascii=False), flush=True)
    json.dump(out, open(os.path.join(REPO, "results/solo_aprobadas.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
