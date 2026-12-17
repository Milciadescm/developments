"""Entrada en el MSS / OB (pedido del 11 dic 2026: "en el instante en que el indicador marcó el -OB en el MSS, una venta hubiera sido perfecta").

Lógica escrita desde las definiciones ICT y la parte de ICT Concepts [LuxAlgo] que comparte el usuario (swings de 10 velas, OB con
cuerpo de vela). No es una copia del indicador; replica la idea:
  - Swing alto: high[10] mayor que los 10 máximos siguientes (se confirma 10 velas después). Swing bajo, al revés.
  - Ruptura bajista: una vela cierra debajo del último swing bajo. Si la estructura venía alcista, es MSS; si no, BOS.
  - -OB: entre el swing bajo y la ruptura, la vela con el cuerpo más alto; el bloque va de su cuerpo bajo a su máximo.
  - Barrido de liquidez compradora: antes de romper, el precio pasó el swing alto anterior (sweep -> MSS).
  (todo al revés para compras y +OB)
Entradas probadas:
  "mss"    : al cierre de la vela que rompe (el instante del MSS).
  "retest" : orden límite en el borde inferior del -OB (o superior del +OB), válida 24 velas.
Stop: máximo del barrido (el alto entre el swing bajo y la ruptura) + spread + 0.1 ATR diario. Objetivos 2R y 3R, salida a los 3 días.
Filtros (las confluencias, una por una): con barrido, solo MSS, killzones KZP (Londres 02-05, NY AM 09:30-11, NY PM 13:30-16 NY),
mitad cara/barata del rango de 5 días.
    python -m fibfvg.ob_mss [XAUUSD] [15min|1h|4h] -> results/ob_mss_<SYM>_<tf>.json
Sesgo diario: cierre de ayer contra la media de 20 días (ventas solo con el oro bajo la media).
"""
import json
import sys

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .pips import PIP

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz=NY)
L = 10
SWAP = {"XAUUSD": 0.05, "XAGUSD": 0.05, "US500": 0.05, "NAS100": 0.05, "BTCUSD": 0.15}


def load(sym, tf="15min"):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    if tf != "15min":
        d = d.resample(tf).agg(dict(Open="first", High="max", Low="min", Close="last", Spread="max")).dropna()
    day = d.groupby(d.index.date).agg(H=("High", "max"), L=("Low", "min"), C=("Close", "last"))
    tr = pd.concat([day.H - day.L, (day.H - day.C.shift()).abs(), (day.L - day.C.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().shift()
    d["atr"] = pd.Series(d.index.date, index=d.index).map(atr).values
    sma = day.C.rolling(20).mean().shift()
    d["sesgo"] = np.sign(pd.Series(d.index.date, index=d.index).map(day.C.shift() - sma).values)
    d["rh5"] = pd.Series(d.index.date, index=d.index).map(day.H.rolling(5).max().shift()).values
    d["rl5"] = pd.Series(d.index.date, index=d.index).map(day.L.rolling(5).min().shift()).values
    return d


def killzone(ts):
    m = ts.hour * 60 + ts.minute
    return 120 <= m < 300 or 570 <= m < 660 or 810 <= m < 960


def senales(d):
    O, H, Lo, C = d.Open.values, d.High.values, d.Low.values, d.Close.values
    n = len(d)
    top = btm = None            # (precio, índice)
    prev_top = prev_btm = None
    tendencia = 0
    top_roto = btm_roto = True
    out = []
    for i in range(2 * L, n):
        j = i - L
        if H[j] > H[j + 1:i + 1].max() and H[j] >= H[j - L:j].max():
            prev_top, top, top_roto = top, (H[j], j), False
        if Lo[j] < Lo[j + 1:i + 1].min() and Lo[j] <= Lo[j - L:j].min():
            prev_btm, btm, btm_roto = btm, (Lo[j], j), False
        # ruptura bajista
        if btm and not btm_roto and C[i] < btm[0]:
            btm_roto = True
            k0 = btm[1]
            seg = slice(k0, i)
            body_top = np.maximum(O[seg], C[seg])
            k = k0 + int(np.argmax(body_top))
            barrido_px = H[seg].max()
            sweep = top is not None and top[1] < i and barrido_px > (top[0] if top[1] > k0 or prev_top is None else prev_top[0])
            out.append(dict(i=i, lado=-1, mss=tendencia >= 0, sweep=bool(sweep), ob_top=H[k], ob_bot=min(O[k], C[k]), ext=barrido_px))
            tendencia = -1
        if top and not top_roto and C[i] > top[0]:
            top_roto = True
            k0 = top[1]
            seg = slice(k0, i)
            body_bot = np.minimum(O[seg], C[seg])
            k = k0 + int(np.argmin(body_bot))
            barrido_px = Lo[seg].min()
            sweep = btm is not None and btm[1] < i and barrido_px < (btm[0] if btm[1] > k0 or prev_btm is None else prev_btm[0])
            out.append(dict(i=i, lado=1, mss=tendencia <= 0, sweep=bool(sweep), ob_top=max(O[k], C[k]), ob_bot=Lo[k], ext=barrido_px))
            tendencia = 1
    return out


def simular(d, s, modo, sym, R):
    H, Lo, C, idx = d.High.values, d.Low.values, d.Close.values, d.index
    i, dr = s["i"], s["lado"]
    atr = d.atr.values[i]
    if not np.isfinite(atr) or atr <= 0: return None
    sp = SYMBOLS[sym].spread
    stop = s["ext"] + dr * -1 * (sp + 0.1 * atr) if dr == -1 else s["ext"] - sp - 0.1 * atr
    if dr == -1: stop = s["ext"] + sp + 0.1 * atr
    if modo == "mss":
        e, k_in = C[i], i
    else:
        e = s["ob_bot"] if dr == -1 else s["ob_top"]
        k_in = None
        for k in range(i + 1, min(i + 25, len(C))):
            if (H[k] >= e) if dr == -1 else (Lo[k] <= e):
                k_in = k; break
            if (Lo[k] <= e - (stop - e) * R) if dr == -1 else (H[k] >= e + (e - stop) * R):
                break                                     # se fue sin volver: no entra
        if k_in is None: return None
    risk = abs(e - stop)
    if risk <= 2 * sp: return None
    tp = e + dr * R * risk
    px, k_out = None, None
    fin = min(k_in + 3 * BPD, len(C) - 1)
    for k in range(k_in + (0 if modo == "retest" else 1), fin + 1):
        if (H[k] >= stop) if dr == -1 else (Lo[k] <= stop): px, k_out = stop, k; break
        if k > k_in or modo == "mss":
            if (Lo[k] <= tp) if dr == -1 else (H[k] >= tp): px, k_out = tp, k; break
    if px is None: px, k_out = C[fin], fin
    noches = max(0, (idx[k_out].date() - idx[k_in].date()).days)
    bruto = dr * (px - e)
    r = (bruto - sp - SWAP.get(sym, 0.05) / 365 * e * noches) / risk
    eq = (d.rh5.values[i] + d.rl5.values[i]) / 2
    zona = (e >= eq) if dr == -1 else (e <= eq)
    sesgo = d.sesgo.values[i] == dr
    return dict(t=str(idx[i])[:16], lado="venta" if dr == -1 else "compra", R=round(r, 3), pips=round(bruto / PIP[sym], 1),
                stop_pips=round(risk / PIP[sym], 1), mss=s["mss"], sweep=s["sweep"], kz=killzone(idx[i]), zona=bool(zona), sesgo=bool(sesgo),
                mitad=1 if idx[i] < SPLIT else 2)


def st(z):
    if len(z) < 5: return dict(n=len(z))
    r = np.array([x["R"] for x in z]); h = np.array([x["mitad"] for x in z])
    eq, pk, dd = 1.0, 1.0, 0.0
    for x in r: eq *= 1 + 0.0075 * x; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
    p = np.array([x["pips"] for x in z])
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                gana=round(float((r > 0).mean()), 2), mitad1=round(float(r[h == 1].mean()), 3), mitad2=round(float(r[h == 2].mean()), 3),
                caida_pct=round(100 * dd, 1), pips_media=round(float(p.mean()), 1), stop_pips_mediana=round(float(np.median([x["stop_pips"] for x in z]))))


FILTROS = {
    "todas": lambda x: True,
    "MSS": lambda x: x["mss"],
    "MSS+barrido": lambda x: x["mss"] and x["sweep"],
    "MSS+barrido+killzone": lambda x: x["mss"] and x["sweep"] and x["kz"],
    "MSS+barrido+zona": lambda x: x["mss"] and x["sweep"] and x["zona"],
    "MSS+barrido+killzone+zona": lambda x: x["mss"] and x["sweep"] and x["kz"] and x["zona"],
    "MSS+sesgo diario": lambda x: x["mss"] and x["sesgo"],
    "MSS+barrido+sesgo": lambda x: x["mss"] and x["sweep"] and x["sesgo"],
    "MSS+barrido+sesgo+zona": lambda x: x["mss"] and x["sweep"] and x["sesgo"] and x["zona"],
}
BPD = 96


def _fomc48(x):
    from .fomc_barrido import FOMC
    t = pd.Timestamp(x["t"], tz=NY)
    return any(pd.Timestamp(f"{f} 14:00", tz=NY) <= t <= pd.Timestamp(f"{f} 14:00", tz=NY) + pd.Timedelta(hours=48) for f in FOMC)


FILTROS["FOMC48h+MSS"] = lambda x: x["mss"] and _fomc48(x)
FILTROS["FOMC48h+MSS+barrido"] = lambda x: x["mss"] and x["sweep"] and _fomc48(x)


def main(sym="XAUUSD", tf="15min"):
    global BPD
    BPD = {"15min": 96, "1h": 24, "4h": 6}[tf]
    d = load(sym, tf)
    sg = senales(d)
    res = dict(simbolo=sym, marco=tf, datos=f"{d.index[0].date()} a {d.index[-1].date()}", senales=len(sg))
    for modo in ("mss", "retest"):
        for R in (2, 3):
            ops = [x for x in (simular(d, s, modo, sym, R) for s in sg) if x]
            res[f"{modo}_{R}R"] = {f: st([x for x in ops if fn(x)]) for f, fn in FILTROS.items()}
    json.dump(res, open(f"results/ob_mss_{sym}_{tf}.json", "w"), indent=1, ensure_ascii=False)
    return res


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else "XAUUSD", sys.argv[2] if len(sys.argv) > 2 else "15min")
    print(r["simbolo"], r["datos"], "señales", r["senales"])
    for k, v in r.items():
        if isinstance(v, dict):
            print(k)
            for f, s in v.items(): print("  ", f.ljust(28), s)
