"""¿Puede la cuenta real llegar a 0? (16 dic 2026). Hipotético (backtest + Monte Carlo).

Operación por operación (no por meses): se re-muestrean las operaciones reales del backtest nov 2022 - dic 2026 de cada
estrategia (Poisson por mes), con el freno del Ultimate y los lotes reales en pasos de 0.01 (ultimate_real.step).
Sin inyecciones de GFT: la cuenta real sola desde $2,500, 36 meses. Tres casos de ventaja:
  backtest  : las operaciones tal como salieron
  mitad     : a cada operación se le resta la mitad de la ganancia media de su estrategia
  cero      : se le resta toda la ganancia media (el bot no tiene ventaja; solo azar y costos)
  negativa  : se le resta 1.5 veces la ganancia media (el mercado cambió y el bot pierde)
    python -m fibfvg.ruina <carpeta largo3> -> results/ruina.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INI = pd.Timestamp("2022-11-01", tz="UTC"); FIN = pd.Timestamp("2026-12-05", tz="UTC")
START, MESES, N = 2_500, 36, 1000
ULT = (dict(B24=4, BSLbtc=4.5, ORIoro=1.0, AMDoro=0.5, F2F=1.0), True, False)
PRU = (dict(B24=1, BSLbtc=1.5, F2F=0.5), False, False)
PRU_F = (dict(B24=1, BSLbtc=1.5, F2F=0.5), True, False)                                       # prudente con freno (16 dic)
ULT15 = (dict(B24=6, BSLbtc=6.75, ORIoro=1.5, AMDoro=0.75, F2F=1.5), True, False)             # Ultimate x1.5
ULT2 = (dict(B24=8, BSLbtc=9, ORIoro=2.0, AMDoro=1.0, F2F=2.0), True, False)                  # Ultimate x2
PERFILES = {"Ultimate": ULT, "Prudente": PRU, "Prudente con freno": PRU_F, "Ultimate x1.5": ULT15, "Ultimate x2": ULT2}


def simular(U, ops, cfg, resta, seed=11):
    w, fr, cs = cfg
    anios = (FIN - INI).days / 365.25
    g = {}
    for o in ops:
        if w.get(o[1], 0) > 0: g.setdefault(o[1], []).append(o)
    media = {k: float(np.mean([o[2] for o in v])) for k, v in g.items()}
    lam = {k: len(v) / (anios * 12) for k, v in g.items()}
    rng = np.random.default_rng(seed)
    fin, dds, parada = np.zeros(N), np.zeros(N), np.zeros(N, bool)
    for p in range(N):
        b, s, pk, dd, sin_op = START, dict(losses=0, peak=START), START, 0.0, 0
        for m in range(MESES):
            lote = []
            for k, v in g.items(): lote += [v[i] for i in rng.integers(len(v), size=rng.poisson(lam[k]))]
            rng.shuffle(lote); hizo = False
            for t, k, r, mr, cx in lote:
                f = U.riesgo(w, k, cx, b, s, fr, cs)
                if f == 0: continue
                s["peak"] = max(s["peak"], b)
                nb = U.step(b, r - resta * media[k], mr, f, s); hizo |= nb != b
                b = max(nb, 0.0); pk = max(pk, b); dd = max(dd, 1 - b / pk)
            sin_op = 0 if hizo else sin_op + 1
        fin[p], dds[p], parada[p] = b, dd, sin_op >= 6
    pc = lambda x, q: round(float(np.percentile(x, q)))
    return dict(final_peor=pc(fin, 0), final_5=pc(fin, 5), final_mediana=pc(fin, 50), final_95=pc(fin, 95),
                bajo_1250_pct=round(100 * float((fin < 1_250).mean()), 1), bajo_250_pct=round(100 * float((fin < 250).mean()), 1),
                cero_pct=round(100 * float((fin < 25).mean()), 1), ya_no_opera_pct=round(100 * float(parada.mean()), 1),
                caida_mediana=round(100 * float(np.median(dds)), 1), caida_95=round(100 * float(np.percentile(dds, 95)), 1),
                caida_peor=round(100 * float(dds.max()), 1), caida_50_o_mas_pct=round(100 * float((dds >= 0.5).mean()), 1),
                caida_30_o_mas_pct=round(100 * float((dds >= 0.3).mean()), 1),
                r_medio_por_op={k: round(v, 3) for k, v in media.items()})


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar("2017-01-01", str(FIN.date()))
    from . import completo_real
    from . import ultimate_real as U
    _, _, _, con_f2f = completo_real.construir()
    oo = [o for o in con_f2f if INI <= o[0] < FIN]
    ruta = os.path.join(REPO, "results/ruina.json")
    out = json.load(open(ruta)) if os.path.exists(ruta) else dict(nota="hipotético; ver encabezado de fibfvg/ruina.py", inicio=START, meses=MESES, caminos=N, res={})
    out.setdefault("historia", {})
    elegir = os.environ.get("PERFILES", ",".join(PERFILES)).split(",")
    for nom in elegir:
        cfg = PERFILES[nom]
        b, dd, mes, n = U.jugar(oo, cfg, start=100_000)
        anios = (FIN - INI).days / 365.25
        out["historia"][nom] = dict(anual_pct=round(100 * ((b / 100_000) ** (1 / anios) - 1), 1), caida_pct=round(100 * dd, 1), operaciones=n)
        print(nom, "historia desde $100K:", out["historia"][nom], flush=True)
        b, dd, mes, n = U.jugar(oo, cfg, start=START)
        out["historia"][nom].update(desde_2500_final=round(b), desde_2500_caida_pct=round(100 * dd, 1))
        for caso, resta in (("backtest", 0.0), ("mitad", 0.5), ("cero", 1.0), ("negativa", 1.5)):
            r = simular(U, oo, cfg, resta); out["res"][f"{nom} | {caso}"] = r
            print(nom, caso, r, flush=True)
    json.dump(out, open(ruta, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1])
