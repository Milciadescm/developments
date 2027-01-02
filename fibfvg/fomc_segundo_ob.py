"""Segundo -OB después de la noticia (pendiente desde el 10 dic 2026). Hipotético.

Idea del usuario: el día del FOMC el precio barre el alto (primer -OB = alto de la noticia), cae, y luego regresa
sin llegar a ese alto: forma un alto más bajo (segundo -OB). Vender ahí da el segundo tramo de la caída.
Espejo: barre el bajo, sube, forma un bajo más alto (segundo +OB) -> compra.

Regla mecánica (sin mirar el futuro), por evento:
  1. Rango previo = 5 días NY antes del FOMC + la mañana hasta las 14:00 (igual que fomc_barrido).
  2. Barrido entre las 14:00 del FOMC y las 17:00 NY del día siguiente; después, una vela M15 cierra otra vez dentro.
  3. Primer -OB: X = extremo desde las 14:00 hasta ese cierre. Desde ahí, hasta 5 días: en velas H1, un alto de
     fractal (2 velas a cada lado) más bajo que X = segundo -OB (alto más bajo, LH). Se confirma 2 velas H1 después.
  4. Entradas probadas (venta; compra en espejo):
       "confirmacion": al cierre de la 2a vela H1 después del LH.
       "retest_ob":    orden limitada en la apertura de la última vela alcista H1 antes de la caída desde el LH
                       (el -OB), válida 48 h después de la confirmación.
       "bos":          cierre H1 por debajo del bajo del primer tramo (entre X y el LH).
     Stop = LH + colchón (spread + 10 % del ATR diario). Si el precio pasa del stop antes de entrar, no hay operación.
  5. Objetivo 2R o 3R; salida por tiempo a los 5 días. Stop y objetivo en la misma vela M15 = stop.
Costos: spread y swap del 5 % anual por noche. Control: la misma regla en todos los días que NO son FOMC.
    python -m fibfvg.fomc_segundo_ob -> results/fomc_segundo_ob.json
"""
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .fomc_barrido import FOMC, SPLIT
from .pips import PIP

NY = "America/New_York"
SWAP = 0.05


def load(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    d["dia"] = d.index.date
    daily = d.groupby("dia").agg(H=("High", "max"), L=("Low", "min"), C=("Close", "last"))
    tr = pd.concat([daily.H - daily.L, (daily.H - daily.C.shift()).abs(), (daily.L - daily.C.shift()).abs()], axis=1).max(axis=1)
    daily["atr"] = tr.rolling(14).mean().shift()
    h1 = d[["Open", "High", "Low", "Close"]].resample("1h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    return d, daily, h1


def salir(m, t0, e, stop, dr, R, sym, t_fin):
    risk = abs(e - stop)
    tp = e + dr * R * risk
    w = m[(m.index > t0) & (m.index <= t_fin)]
    px, tx = None, None
    for ts, b in zip(w.index, w[["High", "Low", "Close"]].values):
        H, L, C = b
        if (H >= stop) if dr == -1 else (L <= stop): px, tx = stop, ts; break
        if (L <= tp) if dr == -1 else (H >= tp): px, tx = tp, ts; break
    if px is None:
        if len(w) == 0: return None
        px, tx = w.Close.iloc[-1], w.index[-1]
    noches = max(0, (tx.normalize() - t0.normalize()).days)
    costo = SYMBOLS[sym].spread + e * SWAP / 365 * noches
    return dict(R=(dr * (px - e) - costo) / risk, pips=dr * (px - e) / PIP[sym], stop_pips=risk / PIP[sym])


def evento(d, daily, h1, dia, sym):
    dias = list(daily.index)
    if dia not in daily.index: return []
    i = dias.index(dia)
    if i < 20 or i + 6 >= len(dias): return []
    t14 = pd.Timestamp(f"{dia} 14:00", tz=NY)
    prev = d[(d.dia >= dias[i - 5]) & (d.index < t14)]
    if len(prev) < 50: return []
    rh, rl = prev.High.max(), prev.Low.min()
    fin_vent = pd.Timestamp(f"{dias[i + 1]} 17:00", tz=NY)
    lim = pd.Timestamp(f"{dias[i + 5]} 16:45", tz=NY)
    atr = daily.atr[dia]; sp = SYMBOLS[sym].spread
    w = d[(d.index >= t14) & (d.index <= fin_vent)]
    barrio, X, t_in = None, None, None
    hx, lx = -np.inf, np.inf
    for ts, b in w.iterrows():
        hx, lx = max(hx, b.High), min(lx, b.Low)
        if barrio is None:
            if b.High > rh: barrio = -1
            elif b.Low < rl: barrio = 1
        if barrio == -1 and b.Close < rh: X, t_in = hx, ts; break
        if barrio == 1 and b.Close > rl: X, t_in = lx, ts; break
    if X is None: return []
    dr = barrio
    hh = h1[(h1.index > t_in) & (h1.index <= lim)]
    Hs, Ls, Os, Cs, ix = hh.High.values, hh.Low.values, hh.Open.values, hh.Close.values, hh.index
    out = []
    for k in range(2, len(hh) - 2):
        # alto más bajo (venta) / bajo más alto (compra), fractal 2 y 2
        if dr == -1:
            ok = Hs[k] == Hs[k - 2:k + 3].max() and Hs[k] < X and Hs[:k].max() < X if k else False
            lh = Hs[k]; tramo = Ls[:k].min()
            if not ok or lh <= tramo: continue
            if Hs[k + 1:k + 3].max() > lh: continue
        else:
            ok = Ls[k] == Ls[k - 2:k + 3].min() and Ls[k] > X and Ls[:k].min() > X
            lh = Ls[k]; tramo = Hs[:k].max()
            if not ok or lh >= tramo: continue
            if Ls[k + 1:k + 3].min() < lh: continue
        stop = lh + sp + 0.1 * atr if dr == -1 else lh - sp - 0.1 * atr
        t_conf = ix[k + 2] + pd.Timedelta(hours=1)          # cierre de la 2a vela después del LH
        base = dict(dia=str(dia), lado="venta" if dr == -1 else "compra", lh=round(lh, 2), X=round(X, 2),
                    mitad=1 if t_conf < SPLIT else 2)
        fin = lambda t: t + pd.Timedelta(days=5)
        # confirmación
        e = Cs[k + 2]
        if dr * (e - stop) > 0 and abs(e - stop) > 2 * sp:
            for R in (2, 3):
                r = salir(d, t_conf, e, stop, dr, R, sym, fin(t_conf))
                if r: out.append({**base, "entrada": "confirmacion", "obj": R, **r})
        # retest del -OB (última vela a favor del retroceso antes del LH)
        ob = None
        for j in range(k, max(-1, k - 6), -1):
            if (Cs[j] > Os[j]) if dr == -1 else (Cs[j] < Os[j]): ob = Os[j]; break
        if ob is not None and dr * (ob - stop) > 0:
            m = d[(d.index >= t_conf) & (d.index <= t_conf + pd.Timedelta(hours=48))]
            for ts, b in zip(m.index, m[["High", "Low"]].values):
                if (b[0] >= stop) if dr == -1 else (b[1] <= stop): break
                if (b[0] >= ob) if dr == -1 else (b[1] <= ob):
                    if abs(ob - stop) > 2 * sp:
                        for R in (2, 3):
                            r = salir(d, ts, ob, stop, dr, R, sym, fin(ts))
                            if r: out.append({**base, "entrada": "retest_ob", "obj": R, **r})
                    break
        # BOS: cierre más allá del bajo del primer tramo
        for j in range(k + 2, len(hh)):
            if (Hs[j] >= stop) if dr == -1 else (Ls[j] <= stop): break
            if (Cs[j] < tramo) if dr == -1 else (Cs[j] > tramo):
                e, tb = Cs[j], ix[j] + pd.Timedelta(hours=1)
                for R in (2, 3):
                    r = salir(d, tb, e, stop, dr, R, sym, fin(tb))
                    if r: out.append({**base, "entrada": "bos", "obj": R, **r})
                break
        break                                              # solo el primer segundo -OB del evento
    return out


def st(z):
    if len(z) < 3: return dict(n=len(z), R=round(float(np.mean([x["R"] for x in z])), 2) if z else None)
    r = np.array([x["R"] for x in z]); h = np.array([x["mitad"] for x in z])
    eq = pk = 1.0; dd = 0.0
    for x in r: eq *= 1 + 0.0075 * x; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
    s = r.std(ddof=1)
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (s / np.sqrt(len(r)))) if s else 0, 2),
                gana=round(float((r > 0).mean()), 2),
                mitad1=round(float(r[h == 1].mean()), 3) if (h == 1).any() else None,
                mitad2=round(float(r[h == 2].mean()), 3) if (h == 2).any() else None,
                caida_pct=round(100 * dd, 1), pips_media=round(float(np.mean([x["pips"] for x in z])), 1),
                stop_pips_mediana=round(float(np.median([x["stop_pips"] for x in z]))))


def main(sym):
    d, daily, h1 = load(sym)
    fomc = [f for f in FOMC if f in daily.index]
    ev = [x for f in fomc for x in evento(d, daily, h1, f, sym)]
    ctrl = [x for f in daily.index if f not in set(FOMC) and pd.Timestamp(f).weekday() < 5
            for x in evento(d, daily, h1, f, sym)]
    res = dict(simbolo=sym, fomc_en_datos=len(fomc), eventos_con_segundo_ob=len({x["dia"] for x in ev}))
    for nombre, z in (("FOMC", ev), ("control_no_FOMC", ctrl)):
        res[nombre] = {}
        for ent in ("confirmacion", "retest_ob", "bos"):
            for R in (2, 3):
                for lado in ("venta", "compra", "ambos"):
                    q = [x for x in z if x["entrada"] == ent and x["obj"] == R and (lado == "ambos" or x["lado"] == lado)]
                    res[nombre][f"{ent} {R}R {lado}"] = st(q)
    res["operaciones_FOMC"] = [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items()}
                               for x in ev if x["obj"] == 3]
    return res


if __name__ == "__main__":
    todo = {}
    for s in ("XAUUSD", "NAS100", "US500", "BTCUSD"):
        r = main(s); todo[s] = r
        print(s, "FOMC", r["fomc_en_datos"], "con segundo OB", r["eventos_con_segundo_ob"])
        for g in ("FOMC", "control_no_FOMC"):
            for k, v in r[g].items():
                if "ambos" in k or "venta" in k: print("  ", g[:7], k.ljust(26), v)
    json.dump(todo, open("results/fomc_segundo_ob.json", "w"), indent=1, ensure_ascii=False, default=float)
