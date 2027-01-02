"""Bot por pips (15 dic 2026): las mismas operaciones de FVG a liquidez (fibfvg/ciclo.py, FVG-B -> LIQ), pero filtradas y medidas
en pips. Regla del fundador: 1R = 100 pips en todos los mercados; meta 500 pips por semana. Hipotético.
Filtros: stop <= 100 pips (el riesgo nunca pasa de 1R de 100 pips) y objetivo >= 100 o >= 200 pips.
Con dinero fijo por pip (el mismo $ por pip en todos los mercados), los pips sí se pueden sumar: 1 pip = el mismo dinero.
    python -m fibfvg.pips_bot -> results/pips_bot.json
"""
import json

import numpy as np
import pandas as pd

from .ciclo import operaciones, SPLIT

MERCADOS = {"XAUUSD": 0, "US500": 0, "NAS100": 2, "BTCUSD": 0, "XAGUSD": 0}


def main():
    ops = []
    for sym, ret in MERCADOS.items():
        for dr in (1, -1):
            ops += [dict(o, sym=sym) for o in operaciones(sym, dr, retraso=ret) if o["en"] == "FVG-B" and o["obj"] == "LIQ" and not o["tarde"]]
    df = pd.DataFrame(ops)
    out = dict(nota="hipotético; pips netos de spread; nunca se suman pips de mercados distintos salvo con dinero fijo por pip")
    print(f"{'filtro':34s} {'mercado':8s} {'ops/sem':>7s} {'stop':>5s} {'obj':>5s} {'pips/op':>8s} {'pips/sem':>8s} {'t':>6s} {'m1':>7s} {'m2':>7s}")
    for fn, f in (("todas", lambda x: x), ("stop <= 100", lambda x: x[x.stop_pips <= 100]),
                  ("stop <= 100 y objetivo >= 100", lambda x: x[(x.stop_pips <= 100) & (x.obj_pips >= 100)]),
                  ("stop <= 100 y objetivo >= 200", lambda x: x[(x.stop_pips <= 100) & (x.obj_pips >= 200)])):
        out[fn] = {}
        g = f(df)
        for sym in list(MERCADOS) + ["TODOS (dinero fijo por pip)"]:
            h = g if sym.startswith("TODOS") else g[g.sym == sym]
            if sym.startswith("TODOS"): h = h[h.sym.isin(["XAUUSD", "US500", "NAS100"])]
            if len(h) < 10: continue
            sem = (h.t.max() - h.t.min()).days / 7
            p = h.pips.values
            fila = dict(n=len(h), por_semana=round(len(h) / sem, 2), stop=round(float(h.stop_pips.median())), obj=round(float(h.obj_pips.median())),
                        pips_por_op=round(float(p.mean()), 1), pips_por_semana=round(float(p.sum() / sem)),
                        t=round(float(p.mean() / p.std(ddof=1) * np.sqrt(len(p))), 2),
                        m1=round(float(h[h.mitad == 1].pips.mean()), 1), m2=round(float(h[h.mitad == 2].pips.mean()), 1),
                        aciertos_pct=round(float((p > 0).mean() * 100)))
            out[fn][sym] = fila
            print(f"{fn:34s} {sym[:8]:8s} {fila['por_semana']:7.2f} {fila['stop']:5d} {fila['obj']:5d} {fila['pips_por_op']:8.1f} {fila['pips_por_semana']:8d} {fila['t']:6.2f} {fila['m1']:7.1f} {fila['m2']:7.1f}")
    json.dump(out, open("results/pips_bot.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
