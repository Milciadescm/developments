"""De FVG a FVG (15 dic 2026): entrada en el retesteo del FVG que deja el MSS después de un barrido, salida en el FVG contrario. Hipotético.

Idea del usuario (oro, 14 dic): barrido del bajo 3,652, MSS al alza, FVG 3,668-3,673; comprar en el retesteo del FVG y cerrar en el
FVG bajista de arriba (~3,697-3,703). Espejo para ventas.
Reglas (M15, todo calculado con velas cerradas):
  1. Barrido: la vela k hace un bajo menor que el de las 32 velas anteriores (8 h) -> liquidez vendedora tomada (ventas: alto).
  2. MSS: en las 16 velas siguientes (4 h) una vela cierra encima del alto de las 8 velas anteriores al barrido.
  3. FVG de entrada: el último FVG alcista (bajo de la vela 3 > alto de la vela 1) formado entre el barrido y 2 velas después del MSS.
  4. Entrada: orden límite en el borde superior del FVG, válida 32 velas (8 h) desde el MSS; se cancela si antes toca el stop.
  5. Stop: A = bajo del barrido - spread; B = borde inferior del FVG - spread (más corto).
  6. Objetivo (TP1): el borde inferior del FVG bajista más cercano encima de la entrada, formado en los 5 días previos y aún sin tocar.
     Se exige objetivo >= 1R.
  7. Salida: objetivo, stop o tiempo: "24h" (96 velas y viernes 16:00 NY, apto para GFT) o "5d" (480 velas, cuenta real).
  Filtro opcional "discount": compra solo si la entrada está por debajo de la mitad del rango de las 24 h previas (ventas: premium).
Costo: un spread por operación (config.SYMBOLS). Una operación a la vez por mercado y dirección.
Controles: R por operación, t, mitades (2025-08-19), aciertos; pips de stop, objetivo y resultado por mercado (fibfvg/pips.py).
    python -m fibfvg.fvg2fvg -> results/fvg2fvg.json
"""
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .pips import PIP

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz=NY)
MERCADOS = ["XAUUSD", "XAGUSD", "BTCUSD", "US500", "NAS100"]
BARRIDO, MSS_MAX, REF, ESPERA, MEMORIA = 32, 16, 8, 32, 480


def cargar(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    return d[["Open", "High", "Low", "Close"]]


def operaciones(sym, dr, stop_tipo, salida, tope=None):
    d = cargar(sym)
    O, H, L, C = (d[c].values for c in ("Open", "High", "Low", "Close"))
    if dr == -1:                                   # espejo: ventas = compras en el precio invertido
        O, H, L, C = -O, -L, -H, -C
    T = d.index
    n = len(C); sp = SYMBOLS[sym].spread; pip = PIP[sym]
    lim = 96 if salida == "24h" else 480
    # FVG a favor (alcista en el espejo) y en contra (bajista en el espejo), formados en la vela i
    fav = np.where(L[2:] > H[:-2])[0] + 2          # zona [H[i-2], L[i]]
    con = np.where(H[2:] < L[:-2])[0] + 2          # zona [H[i], L[i-2]]
    con_lo = H[con]
    minL = pd.Series(L).rolling(BARRIDO).min().shift(1).values
    rng_hi = pd.Series(H).rolling(96).max().shift(1).values
    rng_lo = pd.Series(L).rolling(96).min().shift(1).values
    out, libre = [], 0
    k = BARRIDO + REF
    while k < n - 2:
        if not (L[k] < minL[k]) or k < libre:
            k += 1; continue
        ref = H[k - REF:k].max()
        m = next((q for q in range(k + 1, min(k + 1 + MSS_MAX, n)) if C[q] > ref), None)
        if m is None:
            k += 1; continue
        s_low = L[k:m + 1].min()
        cands = fav[(fav >= k + 2) & (fav <= m + 2)]
        cands = [i for i in cands if H[i - 2] > s_low]
        if not cands:
            k = m + 1; continue
        i = cands[-1]; f_lo, f_hi = H[i - 2], L[i]
        e = f_hi
        stop = (s_low if stop_tipo == "A" else f_lo) - sp
        r = e - stop
        if r <= sp:
            k = m + 1; continue
        # objetivo: FVG en contra más cercano encima de la entrada, sin tocar
        sel = (con >= m - MEMORIA) & (con <= m) & (con_lo > e)
        tp = None
        for c_i, lo in sorted(zip(con[sel], con_lo[sel]), key=lambda x: x[1]):
            if H[c_i + 1:m + 1].max(initial=-np.inf) < lo:
                tp = lo; break
        if tp is None or (tp - e) < r:
            k = m + 1; continue
        if tope: tp = min(tp, e + tope * r)
        # entrada límite
        j0 = max(m, i) + 1
        j = None
        for q in range(j0, min(j0 + ESPERA, n)):
            if O[q] <= stop: break  # 26 dic 2026: antes se descartaba la vela que toca entrada Y stop (era una pérdida)
            if L[q] <= e:
                j = q; break
        if j is None:
            k = m + 1; continue
        px = min(O[j], e) if O[j] < e else e
        r = px - stop
        R, fin = None, min(j + lim, n - 1)
        if L[j] <= stop:
            R, x = -1.0, j
        else:
            for q in range(j + 1, fin + 1):
                ny = T[q]
                if salida == "24h" and ny.dayofweek == 4 and ny.hour >= 16:
                    R, x = (C[q] - px) / r, q; break
                if L[q] <= stop: R, x = -1.0, q; break
                if H[q] >= tp: R, x = (tp - px) / r, q; break
            if R is None:
                x = fin; R = (C[x] - px) / r
        mid = (rng_hi[j] + rng_lo[j]) / 2              # en el espejo, discount de la venta = premium real
        out.append(dict(t=T[j], sym=sym, dr=dr, R=R - sp / r, gano=bool(R > 0), stop_pips=r / pip, obj_pips=(tp - px) / pip,
                        pips=R * r / pip, horas=(x - j) / 4, discount=bool(px < mid), mitad=1 if T[j] < SPLIT else 2,
                        e=e, stop=stop, tp=tp, activa=T[j0], vence=T[min(j0 + ESPERA, n - 1)], lim_h=lim / 4))
        libre = x + 1
        k = m + 1
    return out


def con_m5(ops, sym, dr):
    """Repite cada operación con velas M5 (orden real de stop y objetivo dentro de la vela M15). Solo donde hay M5."""
    d = pd.read_csv(f"data/ic/{sym}_M5.csv", index_col=0, parse_dates=True); d.index = d.index.tz_convert(NY)
    O, H, L, C = (d[c].values for c in ("Open", "High", "Low", "Close"))
    if dr == -1: O, H, L, C = -O, -L, -H, -C
    T = d.index; sp = SYMBOLS[sym].spread; out = []
    for o in ops:
        if o["activa"] < T[0]: continue
        a, v = T.searchsorted(o["activa"]), T.searchsorted(o["vence"])
        e, stop, tp = o["e"], o["stop"], o["tp"]; j = None
        for q in range(a, min(v, len(C))):
            if O[q] <= stop: break  # 26 dic 2026: antes se descartaba la vela que toca entrada Y stop (era una pérdida)
            if L[q] <= e: j = q; break
        if j is None:
            out.append(dict(o, R5=None)); continue
        px = min(O[j], e); r = px - stop; R = None
        fin = min(T.searchsorted(T[j] + pd.Timedelta(hours=o["lim_h"])), len(C) - 1)
        if L[j] <= stop: R = -1.0
        else:
            for q in range(j + 1, fin + 1):
                if o["lim_h"] == 24 and T[q].dayofweek == 4 and T[q].hour >= 16: R = (C[q] - px) / r; break
                if L[q] <= stop: R = -1.0; break
                if H[q] >= tp: R = (tp - px) / r; break
            if R is None: R = (C[fin] - px) / r
        out.append(dict(o, R5=R - sp / r))
    return out


def resumen(ops):
    if len(ops) < 5: return dict(n=len(ops))
    r = np.array([o["R"] for o in ops]); m1 = np.array([o["R"] for o in ops if o["mitad"] == 1]); m2 = np.array([o["R"] for o in ops if o["mitad"] == 2])
    anios = (max(o["t"] for o in ops) - min(o["t"] for o in ops)).days / 365.25 or 1
    return dict(n=len(r), por_anio=round(len(r) / anios, 1), R=round(float(r.mean()), 3), t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2),
                aciertos_pct=round(float(np.mean([o["gano"] for o in ops]) * 100), 1),
                mitad1_R=round(float(m1.mean()), 3) if len(m1) else None, mitad2_R=round(float(m2.mean()), 3) if len(m2) else None,
                stop_pips=round(float(np.median([o["stop_pips"] for o in ops]))), obj_pips=round(float(np.median([o["obj_pips"] for o in ops]))),
                horas=round(float(np.median([o["horas"] for o in ops])), 1))


def main():
    out = dict(nota="hipotético; M15 IC; un spread por operación; nunca se suman pips de mercados distintos")
    for stop_tipo in ("A", "B"):
        for salida in ("24h", "5d"):
            clave = f"stop {stop_tipo} | salida {salida}"
            out[clave] = {}
            todas = []
            for sym in MERCADOS:
                for dr, nom in ((1, "compras"), (-1, "ventas")):
                    ops = operaciones(sym, dr, stop_tipo, salida); todas += ops
                    out[clave][f"{sym} {nom}"] = resumen(ops)
                    out[clave][f"{sym} {nom} discount/premium"] = resumen([o for o in ops if o["discount"]])
                out[clave][f"{sym} ambos"] = resumen([o for o in todas if o["sym"] == sym])
            out[clave]["TODOS"] = resumen(todas)
            out[clave]["TODOS discount/premium"] = resumen([o for o in todas if o["discount"]])
            print(f"\n== {clave}")
            for k, v in out[clave].items():
                if v.get("n", 0) >= 5:
                    print(f"  {k:32s} n {v['n']:4d} ({v['por_anio']}/año) R {v['R']:+.3f} t {v['t']:+.2f} ac {v['aciertos_pct']}% "
                          f"m1 {v['mitad1_R']} m2 {v['mitad2_R']} stop {v['stop_pips']} obj {v['obj_pips']} pips, {v['horas']} h")
    # cartera: stop B, 24 h, riesgo fijo % de $100K (como GFT) -> ganancia al año, peor caída, mitades
    ops = {sym: [o for dr in (1, -1) for o in operaciones(sym, dr, "B", "24h")] for sym in MERCADOS}
    out["cartera stop B 24h"] = {}
    print("\n== cartera stop B 24h, $100K, riesgo fijo")
    for nom, syms in (("NAS100", ["NAS100"]), ("NAS100+BTC", ["NAS100", "BTCUSD"]), ("NAS100+BTC+US500", ["NAS100", "BTCUSD", "US500"]),
                      ("NAS100+BTC+US500+oro", ["NAS100", "BTCUSD", "US500", "XAUUSD"])):
        lst = sorted([o for s_ in syms for o in ops[s_]], key=lambda o: o["t"])
        lst = [o for o in lst if o["t"] >= pd.Timestamp("2024-01-23", tz=NY)]          # periodo común con BTC
        anios = (lst[-1]["t"] - lst[0]["t"]).days / 365.25
        for f in (0.1, 0.25, 0.5):
            b, pk, dd, racha, peor_racha = 100_000.0, 100_000.0, 0.0, 0, 0
            for o in lst:
                b += 100_000 * f / 100 * o["R"]; pk = max(pk, b); dd = max(dd, 1 - b / pk)
                racha = racha + 1 if o["R"] < 0 else 0; peor_racha = max(peor_racha, racha)
            fila = dict(riesgo_pct=f, n=len(lst), anual_pct=round((b / 100_000 - 1) * 100 / anios, 1), caida_pct=round(dd * 100, 1), peor_racha=peor_racha)
            out["cartera stop B 24h"][f"{nom} {f}%"] = fila
            print(" ", nom, fila)
    # controles: M5 y objetivo con tope de 3R; peso de las mejores operaciones
    out["control"] = {}
    print("\n== control stop B 24h: M15 vs M5 (mismas operaciones), tope 3R, sin el 5 % mejor")
    for sym in MERCADOS:
        for tope in (None, 3):
            base = [o for dr in (1, -1) for o in operaciones(sym, dr, "B", "24h", tope)]
            m5 = [x for dr in (1, -1) for x in con_m5([o for o in base if o["dr"] == dr], sym, dr)]
            par = [x for x in m5 if x["R5"] is not None]
            r = np.sort([o["R"] for o in base]); corte = r[:int(len(r) * 0.95)]
            fila = dict(tope=tope, n=len(base), R=round(float(r.mean()), 3), R_sin_5pct_mejor=round(float(corte.mean()), 3),
                        n_m5=len(par), sin_llenar_m5=len(m5) - len(par),
                        R_m15_mismas=round(float(np.mean([x["R"] for x in par])), 3) if par else None,
                        R_m5=round(float(np.mean([x["R5"] for x in par])), 3) if par else None,
                        t_m5=round(float(np.mean([x["R5"] for x in par]) / np.std([x["R5"] for x in par], ddof=1) * np.sqrt(len(par))), 2) if len(par) > 5 else None)
            out["control"][f"{sym} tope {tope}"] = fila
            print(" ", sym, fila)
    json.dump(out, open("results/fvg2fvg.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
