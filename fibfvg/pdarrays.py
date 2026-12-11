"""PD Arrays de ICT: ¿el precio reacciona en esos niveles más que en un nivel cualquiera? (11 dic 2026). Hipotético.

Para cada nivel, desde que existe y por hasta 5 días: el PRIMER toque, llegando desde el lado esperado.
Reacción esperada: altos y zonas de oferta -> hacia abajo; bajos y zonas de demanda -> hacia arriba;
niveles neutros (aperturas, equilibrio, números redondos) -> en contra de la dirección de llegada.
Resultado (desde el nivel, sin mirar el futuro): ¿llega primero a +X a favor de la reacción o a -X atravesándolo?
  X = 100 pips en oro (estándar del usuario, 1R = 100 pips) y 0.25 x ATR diario en los demás mercados.
  1:1 -> gana si +1X antes que -1X.   1:2 -> gana si +2X antes que -1X.   Si el toque ya pasa -X en la misma vela: pierde.
  Costo: spread. Máximo 5 días después del toque.
Control: niveles al azar (cierre de una vela al azar del día anterior) con la misma regla.
Implementación propia (no LuxAlgo).   python -m fibfvg.pdarrays -> results/pdarrays.json
"""
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .pips import PIP

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz=NY).value
AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
DIA_NS = 86400 * 10**9


def load(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY).as_unit("ns")
    return d[["Open", "High", "Low", "Close"]]


def trading_days(d):
    x = d.copy(); x.index = x.index + pd.Timedelta(hours=7)          # día de 17:00 a 17:00 NY
    x = x.resample("1D").agg(AGG).dropna(); x.index = x.index - pd.Timedelta(hours=7)
    return x                                                          # índice = inicio (17:00 NY del día anterior)


def niveles(d, sym, rng):
    """Lista (nombre, t_inicio_ns, precio, reaccion: +1 arriba / -1 abajo / 0 neutro)."""
    out = []
    D = trading_days(d)
    fin = D.index + pd.Timedelta("1D")
    for i in range(1, len(D)):
        t0 = D.index[i].value
        out += [("PDH dia anterior", t0, D.High.iloc[i - 1], -1), ("PDL dia anterior", t0, D.Low.iloc[i - 1], 1),
                ("Equilibrio dia anterior", t0, (D.High.iloc[i - 1] + D.Low.iloc[i - 1]) / 2, 0)]
    for regla, nom in (("W-FRI", "semana"), ("ME", "mes")):
        x = d.copy(); x.index = x.index + pd.Timedelta(hours=7)
        g = x.resample(regla).agg(AGG).dropna()
        for j in range(len(g) - 1):
            t0 = (g.index[j] + pd.Timedelta("1D") - pd.Timedelta(hours=7)).value
            H, L = g.High.iloc[j], g.Low.iloc[j]
            out += [(f"Alto {nom} anterior", t0, H, -1), (f"Bajo {nom} anterior", t0, L, 1)]
    # sesiones del día (NY): Asia 20-24 del día anterior, Londres 02-05, apertura de medianoche
    hrs = d.index.hour
    dia = d.index.normalize()
    for dd in np.unique(dia):
        dd = pd.Timestamp(dd)
        a = d[(d.index >= dd - pd.Timedelta(hours=4)) & (d.index < dd)]
        l = d[(d.index >= dd + pd.Timedelta(hours=2)) & (d.index < dd + pd.Timedelta(hours=5))]
        m = d[d.index == dd]
        if len(a) >= 12:
            t0 = dd.value
            out += [("Alto de Asia", t0, a.High.max(), -1), ("Bajo de Asia", t0, a.Low.min(), 1)]
        if len(l) >= 10:
            t0 = (dd + pd.Timedelta(hours=5)).value
            out += [("Alto de Londres", t0, l.High.max(), -1), ("Bajo de Londres", t0, l.Low.min(), 1)]
        if len(m):
            out.append(("Apertura medianoche NY", (dd + pd.Timedelta(minutes=15)).value, m.Open.iloc[0], 0))
    # FVG y OB en H1 y 4h
    for tf, off in (("1h", "0h"), ("4h", "2h")):
        v = d.resample(tf, offset=off).agg(AGG).dropna()
        O, H, L, C, ix = v.Open.values, v.High.values, v.Low.values, v.Close.values, v.index
        dur = pd.Timedelta(tf).value
        for i in range(2, len(v)):
            t0 = ix[i].value + dur
            if L[i] > H[i - 2]: out.append((f"FVG alcista {tf}", t0, L[i], 1))       # borde superior del hueco
            if H[i] < L[i - 2]: out.append((f"FVG bajista {tf}", t0, H[i], -1))
        for i in range(10, len(v) - 3):
            if C[i] < O[i]:
                tope = H[i - 10:i + 1].max()
                for j in range(i + 1, i + 4):
                    if C[j] > tope: out.append((f"OB alcista {tf}", ix[j].value + dur, O[i], 1)); break
            if C[i] > O[i]:
                piso = L[i - 10:i + 1].min()
                for j in range(i + 1, i + 4):
                    if C[j] < piso: out.append((f"OB bajista {tf}", ix[j].value + dur, O[i], -1)); break
    # números redondos (oro cada $50, índices cada 100 puntos, BTC cada 1,000) y control al azar
    paso = {"XAUUSD": 50, "NAS100": 100, "US500": 50, "BTCUSD": 1000}[sym]
    for i in range(1, len(D)):
        t0 = D.index[i].value
        c = D.Close.iloc[i - 1]
        for k in (-1, 1):
            out.append(("Numero redondo", t0, (np.floor(c / paso) + (k > 0)) * paso, 0))
        prev = d[(d.index >= D.index[i - 1]) & (d.index < fin[i - 1])]
        if len(prev):
            out.append(("CONTROL al azar", t0, prev.Close.values[rng.integers(len(prev))], 0))
    return out


def medir(arr, lv, X, sp):
    ts, H, L, C = arr
    nom, t0, p, r = lv
    a = np.searchsorted(ts, t0)
    b = np.searchsorted(ts, t0 + 5 * DIA_NS)
    if a >= len(ts) or a == 0: return None
    pre = C[a - 1]
    if pre == p: return None
    lado = 1 if pre < p else -1                     # 1: el precio está abajo y sube al nivel
    if r == 0: r = -lado                            # neutro: reacción contra la llegada
    if r == lado: return None                       # alto/oferta debe tocarse desde abajo (r=-1, lado=1), etc.
    k = None
    for j in range(a, min(b, len(ts))):
        if L[j] <= p <= H[j]: k = j; break
        if (lado == 1 and L[j] > p) or (lado == -1 and H[j] < p): k = j; break     # gap: lo pasó de golpe
    if k is None: return None
    stop, t1, t2 = p - r * X, p + r * X, p + 2 * r * X
    fin = np.searchsorted(ts, ts[k] + 5 * DIA_NS)
    res1 = res2 = None
    for j in range(k, min(fin, len(ts))):
        hit_stop = (L[j] <= stop) if r == 1 else (H[j] >= stop)
        if hit_stop:
            res1 = -1 if res1 is None else res1; res2 = -1; break
        if j > k:
            if res1 is None and ((H[j] >= t1) if r == 1 else (L[j] <= t1)): res1 = 1
            if (H[j] >= t2) if r == 1 else (L[j] <= t2): res2 = 2; break
    if res1 is None: return None
    if res2 is None: res2 = 0
    c = sp / X
    return dict(nombre=nom, mitad=1 if ts[k] < SPLIT else 2, r11=res1 - c, r12=res2 - c, gana11=res1 > 0, t=int(ts[k]), p=p, r=r)


def st(z, key):
    r = np.array([x[key] for x in z]); h = np.array([x["mitad"] for x in z])
    if len(r) < 10: return dict(n=len(r))
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                mitad1=round(float(r[h == 1].mean()), 3), mitad2=round(float(r[h == 2].mean()), 3))


def main(sym, seed=7):
    rng = np.random.default_rng(seed)
    d = load(sym)
    arr = (d.index.asi8, d.High.values, d.Low.values, d.Close.values)
    D = trading_days(d)
    tr = pd.concat([D.High - D.Low, (D.High - D.Close.shift()).abs(), (D.Low - D.Close.shift()).abs()], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().median())
    X = 100 * PIP[sym] if sym == "XAUUSD" else 0.25 * atr
    sp = SYMBOLS[sym].spread
    z = [m for m in (medir(arr, lv, X, sp) for lv in niveles(d, sym, rng)) if m]
    # premium / discount: ¿el toque está arriba o abajo del equilibrio de la semana anterior (rango de trading)?
    dia = (d.index + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    sem = d.groupby(dia - pd.to_timedelta(dia.dayofweek, unit="D")).agg(H=("High", "max"), L=("Low", "min"))
    for x in z:
        tt = (pd.Timestamp(x["t"], tz="UTC").tz_convert(NY) + pd.Timedelta(hours=7)).tz_localize(None).normalize()
        k = sem.index.searchsorted(tt - pd.Timedelta(days=tt.dayofweek), side="left") - 1
        x["zona"] = None if k < 0 else ("premium" if x["p"] > (sem.H.iloc[k] + sem.L.iloc[k]) / 2 else "discount")
    # rango del impulso: último alto y último bajo de fractal H4 (2 velas a cada lado) ya confirmados al momento del toque
    v = d.resample("4h", offset="2h").agg(AGG).dropna()
    H4, L4, i4 = v.High.values, v.Low.values, v.index.asi8 + pd.Timedelta("4h").value
    sh = [(i4[i + 2], H4[i]) for i in range(2, len(v) - 2) if H4[i] == H4[i - 2:i + 3].max()]
    sl = [(i4[i + 2], L4[i]) for i in range(2, len(v) - 2) if L4[i] == L4[i - 2:i + 3].min()]
    sht, shp = np.array([a for a, _ in sh]), np.array([b for _, b in sh])
    slt, slp = np.array([a for a, _ in sl]), np.array([b for _, b in sl])
    for x in z:
        a, b = np.searchsorted(sht, x["t"]) - 1, np.searchsorted(slt, x["t"]) - 1
        if a < 0 or b < 0: x["zona_imp"] = None; continue
        hi, lo = shp[a], slp[b]
        if hi <= lo or x["p"] > hi or x["p"] < lo: x["zona_imp"] = "fuera del impulso"; continue
        f = (x["p"] - lo) / (hi - lo)
        x["zona_imp"] = "premium" if f > 0.5 else "discount"
        x["ote"] = (f <= 0.38) if x["r"] == 1 else (f >= 0.62)      # zona OTE (61.8-79 % del retroceso, aprox.)
    res_imp = {}
    for zona in ("discount", "premium", "fuera del impulso"):
        for r in (1, -1):
            for ctrl in (False, True):
                q = [x for x in z if x.get("zona_imp") == zona and x["r"] == r and (x["nombre"] == "CONTROL al azar") == ctrl]
                if len(q) >= 10:
                    res_imp[f"{'CONTROL' if ctrl else 'TODOS'} | {zona} | {'compra' if r == 1 else 'venta'}"] = dict(
                        toques=len(q), reacciona_pct=round(100 * np.mean([x["gana11"] for x in q]), 1), uno_a_dos=st(q, "r12"))
    for r in (1, -1):
        q = [x for x in z if x.get("ote") and x["r"] == r and x["nombre"] != "CONTROL al azar"]
        res_imp[f"TODOS | OTE del impulso | {'compra' if r == 1 else 'venta'}"] = dict(
            toques=len(q), reacciona_pct=round(100 * np.mean([x["gana11"] for x in q]), 1), uno_a_dos=st(q, "r12"))
    for nom in sorted({x["nombre"] for x in z}):
        for zona in ("discount", "premium"):
            for r in (1, -1):
                q = [x for x in z if x["nombre"] == nom and x.get("zona_imp") == zona and x["r"] == r]
                if len(q) >= 20:
                    res_imp[f"{nom} | {zona} | {'compra' if r == 1 else 'venta'}"] = dict(
                        toques=len(q), reacciona_pct=round(100 * np.mean([x["gana11"] for x in q]), 1), uno_a_dos=st(q, "r12"))
    res = dict(simbolo=sym, X=round(X, 2), X_pips=round(X / PIP[sym]), arrays={}, zona={}, zona_impulso=res_imp)
    for nom in sorted({x["nombre"] for x in z}):
        for zona in ("discount", "premium"):
            for r in (1, -1):
                q = [x for x in z if x["nombre"] == nom and x["zona"] == zona and x["r"] == r]
                if len(q) >= 10:
                    res["zona"][f"{nom} | {zona} | {'compra' if r == 1 else 'venta'}"] = dict(
                        toques=len(q), reacciona_pct=round(100 * np.mean([x["gana11"] for x in q]), 1),
                        uno_a_dos=st(q, "r12"))
    for zona in ("discount", "premium"):
        for r in (1, -1):
            q = [x for x in z if x["zona"] == zona and x["r"] == r and x["nombre"] != "CONTROL al azar"]
            res["zona"][f"TODOS | {zona} | {'compra' if r == 1 else 'venta'}"] = dict(
                toques=len(q), reacciona_pct=round(100 * np.mean([x["gana11"] for x in q]), 1), uno_a_uno=st(q, "r11"), uno_a_dos=st(q, "r12"))
            q = [x for x in z if x["zona"] == zona and x["r"] == r and x["nombre"] == "CONTROL al azar"]
            if q: res["zona"][f"CONTROL | {zona} | {'compra' if r == 1 else 'venta'}"] = dict(
                toques=len(q), reacciona_pct=round(100 * np.mean([x["gana11"] for x in q]), 1), uno_a_uno=st(q, "r11"))
    for nom in sorted({x["nombre"] for x in z}):
        q = [x for x in z if x["nombre"] == nom]
        res["arrays"][nom] = dict(toques=len(q), reacciona_pct=round(100 * np.mean([x["gana11"] for x in q]), 1),
                                  uno_a_uno=st(q, "r11"), uno_a_dos=st(q, "r12"))
    return res


if __name__ == "__main__":
    todo = {}
    for s in ("XAUUSD", "NAS100", "US500", "BTCUSD"):
        r = main(s); todo[s] = r
        print(s, "X =", r["X_pips"], "pips")
        for k, v in sorted(r["arrays"].items(), key=lambda kv: -kv[1]["reacciona_pct"]):
            print("  ", k.ljust(26), v["toques"], f'{v["reacciona_pct"]}%', "1:1", v["uno_a_uno"].get("R"), v["uno_a_uno"].get("t"),
                  "| 1:2", v["uno_a_dos"].get("R"), v["uno_a_dos"].get("t"), v["uno_a_dos"].get("mitad1"), v["uno_a_dos"].get("mitad2"))
        for k, v in r["zona_impulso"].items():
            if k.startswith(("TODOS", "CONTROL")): print("   IMPULSO", k.ljust(40), v["toques"], f'{v["reacciona_pct"]}%', v["uno_a_dos"])
        for k, v in r["zona"].items():
            if k.startswith(("TODOS", "CONTROL")) and False: print("   ", k.ljust(30), v["toques"], f'{v["reacciona_pct"]}%', v.get("uno_a_uno", {}).get("R"), v["uno_a_dos"] if "uno_a_dos" in v else "")
    json.dump(todo, open("results/pdarrays.json", "w"), indent=1, ensure_ascii=False, default=float)
