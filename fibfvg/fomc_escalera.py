"""Escalera de ventas en el FOMC (idea del 11 dic 2026): con una cartera grande, empezar a vender por encima del rango
y seguir agregando ventas mientras el precio sube durante la mecha de la noticia (al revés para compras).

Regla mecánica (oro M15, mismos 33 FOMC y mismo rango previo que fibfvg/fomc_barrido.py):
  - Desde las 14:00 NY del FOMC hasta las 17:00 NY del día siguiente se ponen órdenes límite escalonadas:
    ventas en alto_rango + k x paso (k = 0..N-1), compras en bajo_rango - k x paso. Paso = fracción del ATR diario.
    Se usa solo el primer lado que se toca.
  - Todas las unidades tienen el mismo tamaño y el mismo stop: el último escalón + colchón (fracción del ATR).
  - Salida de todo: equilibrio del rango, o a los 5 días, o en el stop. Mismo-vela stop/objetivo -> stop.
  - 1R = riesgo de la escalera completa (todas las unidades llenas). Así la cuenta arriesga lo mismo que una sola entrada.
Costos: spread por unidad y swap del 5 % anual.
    python -m fibfvg.fomc_escalera -> results/fomc_escalera.json
"""
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .fomc_barrido import FOMC, NY, SPLIT, SYM, SWAP_ANUAL, load, peor_caida
from .pips import PIP


def evento(d, daily, dia, n, paso_atr, colchon_atr):
    dias = list(daily.index)
    if dia not in daily.index or dias.index(dia) < 20 or dias.index(dia) + 5 >= len(dias):
        return None
    i = dias.index(dia)
    t14 = pd.Timestamp(f"{dia} 14:00", tz=NY)
    prev = d[(d.dia >= dias[i - 5]) & (d.index < t14)]
    rh, rl = prev.High.max(), prev.Low.min()
    fin_vent = pd.Timestamp(f"{dias[i + 1]} 17:00", tz=NY)
    salida_t = pd.Timestamp(f"{dias[i + 5]} 16:45", tz=NY)
    w = d[(d.index >= t14) & (d.index <= salida_t)]
    atr, sp = daily.atr[dia], SYMBOLS[SYM].spread
    paso = paso_atr * atr
    dr = None
    for ts, b in w.iterrows():
        if ts > fin_vent: break
        if b.High >= rh: dr = -1; break
        if b.Low <= rl: dr = 1; break
    if dr is None:
        return dict(fomc=str(dia), lado=None)
    base = rh if dr == -1 else rl
    niveles = [base - dr * k * paso for k in range(n)]
    stop = niveles[-1] - dr * colchon_atr * atr
    eq = (rh + rl) / 2
    riesgo_total = sum(abs(stop - x) for x in niveles)
    llenas, px_sal, t_sal = [], None, None
    for ts, b in w.iterrows():
        if ts <= fin_vent:
            for x in niveles:
                if x not in [l for l, _ in llenas] and ((b.High >= x) if dr == -1 else (b.Low <= x)):
                    llenas.append((x, ts))
        if llenas and ((b.High >= stop) if dr == -1 else (b.Low <= stop)):
            px_sal, t_sal = stop, ts; break
        if llenas and ((b.Low <= eq) if dr == -1 else (b.High >= eq)) and ts > llenas[0][1]:
            px_sal, t_sal = eq, ts; break
    if px_sal is None:
        px_sal, t_sal = w.Close.iloc[-1], w.index[-1]
    bruto = sum(dr * (px_sal - x) for x, _ in llenas)
    costo = sum(sp + SWAP_ANUAL / 365 * x * max(0, (t_sal.date() - t.date()).days) for x, t in llenas)
    return dict(fomc=str(dia), lado="venta" if dr == -1 else "compra", unidades=len(llenas), primera=round(niveles[0], 2),
                ultima_llena=round(llenas[-1][0], 2), stop=round(stop, 2), salida=round(px_sal, 2), stop_pips_ultimo=round(abs(stop - niveles[0]) / PIP[SYM], 1),
                R=round((bruto - costo) / riesgo_total, 3), pips_total_unidades=round(bruto / PIP[SYM], 1),
                mitad=1 if t14 < SPLIT else 2)


def resumen(rows):
    r = np.array([x["R"] for x in rows], float); h = np.array([x["mitad"] for x in rows])
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                ganadoras=f"{int((r > 0).sum())}/{len(r)}", mitad1=round(float(r[h == 1].mean()), 3), mitad2=round(float(r[h == 2].mean()), 3),
                stops=int(sum(x["salida"] == x["stop"] for x in rows)), peor_caida_100k_pct=float(peor_caida([dict(R_x=x["R"]) for x in rows], "x")))


def main():
    d, daily = load()
    out = {}
    for n in (1, 3, 5):
        for paso in (0.25, 0.5):
            for colchon in (0.25, 0.5, 1.0):
                if n == 1 and paso == 0.5: continue
                ev = [e for e in (evento(d, daily, f, n, paso, colchon) for f in FOMC) if e and e.get("lado")]
                out[f"N{n}_paso{paso}_colchon{colchon}"] = dict(resumen(ev), ventas=resumen([e for e in ev if e["lado"] == "venta"]), operaciones=ev)
    json.dump(dict(regla=__doc__, variantes=out), open("results/fomc_escalera.json", "w"), indent=1, ensure_ascii=False)
    return out


if __name__ == "__main__":
    for k, v in main().items():
        print(k, {a: b for a, b in v.items() if a not in ("operaciones", "ventas")}, "ventas R", v["ventas"]["R"], v["ventas"]["n"])
