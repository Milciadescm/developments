"""Barrido de liquidez del FOMC en oro (regla CC-M1, propuesta del 10-11 dic 2026).

Idea a probar (observación del 9-11 dic 2026): el día del FOMC el precio "hace creer" que rompe el rango
(barre el alto o el bajo de los días previos), y luego se da la vuelta con fuerza. Vender el alto del día de la
noticia (o comprar el bajo) sería la entrada óptima.

Regla mecánica (sin mirar el futuro):
  1. Rango previo = alto y bajo de los 5 días de Nueva York antes del FOMC + la mañana del FOMC hasta las 14:00 NY.
  2. Ventana = desde las 14:00 NY del FOMC hasta las 17:00 NY del día siguiente.
  3. Barrido: una vela M15 pasa del alto (o del bajo) del rango. Confirmación: una vela M15 cierra otra vez dentro
     del rango. Entrada al cierre de esa vela, en contra del barrido (venta si barrió el alto, compra si barrió el bajo).
  4. Stop = extremo de la mecha desde las 14:00 + colchón (spread + 10 % del ATR diario de 14 días).
  5. Salidas probadas: equilibrio del rango, lado opuesto del rango, 2R, 3R; salida por tiempo a los 5 días.
     Si el stop y el objetivo caen en la misma vela, cuenta el stop.
Costos: spread de fibfvg/config.SYMBOLS y swap del 5 % anual (fibfvg/swaps.RATE) por noche.
Control: la misma regla en todos los días que NO son FOMC (14:00 NY), para ver si el FOMC es especial.
    python -m fibfvg.fomc_barrido -> results/fomc_barrido.json
"""
import json
from datetime import date

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .news_test import FOMC as FOMC_24_26
from .pips import PIP, VALOR_PIP

NY = "America/New_York"
SYM = "XAUUSD"
SPLIT = pd.Timestamp("2025-08-19", tz=NY)
FOMC_22_23 = {date(2022, 9, 21), date(2022, 11, 2), date(2022, 12, 14), date(2023, 2, 1), date(2023, 3, 22), date(2023, 5, 3),
              date(2023, 6, 14), date(2023, 7, 26), date(2023, 9, 20), date(2023, 11, 1), date(2023, 12, 13), date(2024, 1, 31),
              date(2024, 3, 20), date(2024, 5, 1), date(2024, 6, 12)}
FOMC = sorted(FOMC_22_23 | FOMC_24_26)
SWAP_ANUAL = 0.05
OBJ = ["equilibrio", "lado_opuesto", "2R", "3R"]


def load():
    d = pd.read_csv(f"data/ic/{SYM}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    d["dia"] = d.index.date
    daily = d.groupby("dia").agg(H=("High", "max"), L=("Low", "min"), C=("Close", "last"))
    tr = pd.concat([daily.H - daily.L, (daily.H - daily.C.shift()).abs(), (daily.L - daily.C.shift()).abs()], axis=1).max(axis=1)
    daily["atr"] = tr.rolling(14).mean().shift()          # ATR conocido antes del día
    return d, daily


def evento(d, daily, dia, modo="A"):
    dias = list(daily.index)
    if dia not in daily.index or dias.index(dia) < 20:
        return None
    i = dias.index(dia)
    t14 = pd.Timestamp(f"{dia} 14:00", tz=NY)
    prev = d[(d.dia >= dias[i - 5]) & (d.index < t14)]
    rh, rl = prev.High.max(), prev.Low.min()
    if i + 1 >= len(dias):
        return None
    fin_vent = pd.Timestamp(f"{dias[i + 1]} 17:00", tz=NY)
    salida_t = pd.Timestamp(f"{dias[min(i + 5, len(dias) - 1)]} 16:45", tz=NY)
    w = d[(d.index >= t14) & (d.index <= salida_t)]
    atr = daily.atr[dia]
    sp = SYMBOLS[SYM].spread
    hi_x, lo_x = -np.inf, np.inf
    barrio = None
    for k, (ts, b) in enumerate(w.iterrows()):
        if ts > fin_vent + (pd.Timedelta(hours=24) if modo == "B" else pd.Timedelta(0)):
            break
        hi_x, lo_x = max(hi_x, b.High), min(lo_x, b.Low)
        if barrio is None:
            if b.High > rh: barrio = -1                   # barrió el alto -> buscar venta
            elif b.Low < rl: barrio = 1                   # barrió el bajo -> buscar compra
        if modo == "B" and ts < fin_vent - pd.Timedelta(minutes=15):
            continue                                       # B: espera a que termine la ventana (la mecha ya formada)
        if barrio == -1 and b.Close < rh:
            e, stop, dr = b.Close, hi_x + sp + 0.1 * atr, -1
        elif barrio == 1 and b.Close > rl:
            e, stop, dr = b.Close, lo_x - sp - 0.1 * atr, 1
        else:
            continue
        if modo == "C":                                    # C: stop más allá de la resistencia/soporte mayor (20 días)
            ant = daily.iloc[i - 20:i]
            stop = max(stop, ant.H.max() + sp + 0.1 * atr) if dr == -1 else min(stop, ant.L.min() - sp - 0.1 * atr)
        resto = w.iloc[k + 1:]
        risk = abs(e - stop)
        objs = {"equilibrio": (rh + rl) / 2, "lado_opuesto": rl if dr == -1 else rh, "2R": e + dr * 2 * risk, "3R": e + dr * 3 * risk}
        out = dict(fomc=str(dia), lado="venta" if dr == -1 else "compra", entrada_ny=str(ts)[:16], entrada=round(e, 2),
                   stop=round(stop, 2), rango_alto=round(rh, 2), rango_bajo=round(rl, 2), riesgo=round(risk, 2),
                   stop_pips=round(risk / PIP[SYM], 1), mitad=1 if ts < SPLIT else 2)
        # movimiento máximo a favor antes del stop (o del final) en R
        mfe = 0.0
        for _, x in resto.iterrows():
            if (x.High >= stop if dr == -1 else x.Low <= stop): break
            mfe = max(mfe, (e - x.Low) if dr == -1 else (x.High - e))
        out["mfe_R"] = round(mfe / risk, 2)
        for nom, tp in objs.items():
            if dr * (tp - e) <= 0:                         # objetivo ya pasado: no aplica
                out[f"R_{nom}"] = None; continue
            px, tsal = None, None
            for ts2, x in resto.iterrows():
                if (x.High >= stop) if dr == -1 else (x.Low <= stop):
                    px, tsal = stop, ts2; break
                if (x.Low <= tp) if dr == -1 else (x.High >= tp):
                    px, tsal = tp, ts2; break
            if px is None:
                px, tsal = (resto.Close.iloc[-1], resto.index[-1]) if len(resto) else (e, ts)
            noches = max(0, (tsal.date() - ts.date()).days)
            swap = SWAP_ANUAL / 365 * e * noches
            bruto = dr * (px - e)
            out[f"R_{nom}"] = round((bruto - sp - swap) / risk, 3)
            out[f"pips_{nom}"] = round(bruto / PIP[SYM], 1)
            out[f"obj_pips_{nom}"] = round(abs(tp - e) / PIP[SYM], 1)
        return out
    return dict(fomc=str(dia), lado=None, rango_alto=round(rh, 2), rango_bajo=round(rl, 2),
                nota="sin barrido confirmado" if barrio is None else "barrió y no volvió a cerrar dentro")


def stats(rows, col):
    r = np.array([x[f"R_{col}"] for x in rows if x.get(f"R_{col}") is not None], float)
    h = np.array([x["mitad"] for x in rows if x.get(f"R_{col}") is not None])
    if len(r) < 2: return dict(n=len(r))
    p = np.array([x[f"pips_{col}"] for x in rows if x.get(f"R_{col}") is not None], float)
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                ganadoras=f"{int((r > 0).sum())}/{len(r)}", mitad1=round(float(r[h == 1].mean()), 3) if (h == 1).any() else None,
                mitad2=round(float(r[h == 2].mean()), 3) if (h == 2).any() else None, suma_R=round(float(r.sum()), 1),
                pips_media=round(float(p.mean()), 1), pips_total=round(float(p.sum())))


def peor_caida(rows, col, riesgo=0.0075):
    eq, pk, dd = 1.0, 1.0, 0.0
    for x in rows:
        if x.get(f"R_{col}") is None: continue
        eq *= 1 + riesgo * x[f"R_{col}"]; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
    return round(100 * dd, 2)


def main():
    d, daily = load()
    variantes = {}
    for m in ("B", "C"):
        t = [x for x in (evento(d, daily, f, m) for f in FOMC) if x and x.get("lado")]
        variantes[m] = dict(n=len(t), todas={c: dict(stats(t, c), peor_caida_100k_pct=peor_caida(t, c)) for c in OBJ},
                            ventas={c: stats([e for e in t if e["lado"] == "venta"], c) for c in OBJ}, operaciones=t)
    ev = [evento(d, daily, f) for f in FOMC]
    ev = [e for e in ev if e]
    tr = [e for e in ev if e.get("lado")]
    fset = set(FOMC)
    ctrl = [evento(d, daily, x) for x in daily.index[20:-6] if x not in fset and pd.Timestamp(x).weekday() < 5]
    ctrl = [c for c in ctrl if c and c.get("lado")]
    res = dict(
        regla=__doc__.split("Regla mecánica")[1].split("Control")[0].strip(),
        datos=f"{SYM} M15 IC, {d.index[0].date()} a {d.index[-1].date()} (el FOMC del 9 dic 2026 queda fuera de los datos)",
        eventos_fomc=len(ev), con_entrada=len(tr), ventas=sum(e["lado"] == "venta" for e in tr), compras=sum(e["lado"] == "compra" for e in tr),
        fomc={c: dict(stats(tr, c), peor_caida_100k_pct=peor_caida(tr, c)) for c in OBJ},
        fomc_ventas={c: stats([e for e in tr if e["lado"] == "venta"], c) for c in OBJ},
        fomc_compras={c: stats([e for e in tr if e["lado"] == "compra"], c) for c in OBJ},
        mfe_R_mediana=float(np.median([e["mfe_R"] for e in tr])) if tr else None,
        control_dias_normales={c: stats(ctrl, c) for c in OBJ}, control_n=len(ctrl),
        valor_pip_1_lote=VALOR_PIP[SYM], operaciones=ev,
        variante_B="entrada solo después de terminar la ventana (17:00 NY del día siguiente), con la mecha ya formada",
        variante_C="como A, pero stop más allá del alto/bajo de 20 días (resistencia mayor, tipo OB de origen)", variantes=variantes)
    json.dump(res, open("results/fomc_barrido.json", "w"), indent=1, ensure_ascii=False)
    return res


if __name__ == "__main__":
    r = main()
    print(r["datos"]); print("eventos", r["eventos_fomc"], "entradas", r["con_entrada"], "ventas", r["ventas"], "compras", r["compras"])
    for k in ("fomc", "fomc_ventas", "fomc_compras", "control_dias_normales"):
        print(k); [print("  ", c, v) for c, v in r[k].items()]
    for m, v in r["variantes"].items():
        print("variante", m, "n", v["n"]); [print("  ", c, x) for c, x in v["todas"].items()]; print("   ventas 2R", v["ventas"]["2R"], "ventas eq", v["ventas"]["equilibrio"])
        for e in v["operaciones"]: print("    ", e["fomc"], e["lado"], e["entrada"], e["stop"], e["stop_pips"], e.get("R_equilibrio"), e.get("R_2R"), e.get("R_3R"), e["mfe_R"])
    print("MFE mediana R", r["mfe_R_mediana"], "control n", r["control_n"])
    for e in r["operaciones"]:
        print(e.get("fomc"), e.get("lado"), e.get("entrada"), e.get("stop"), e.get("stop_pips"), e.get("R_equilibrio"), e.get("R_lado_opuesto"), e.get("R_2R"), e.get("R_3R"), e.get("mfe_R"), e.get("nota", ""))
