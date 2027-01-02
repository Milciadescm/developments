"""OB de 4 horas y diario sin mitigar (pendiente desde el 10 dic 2026). Hipotético. Implementación propia (no LuxAlgo).

Definición (sin mirar el futuro):
  - Velas 4h (empiezan 18, 22, 02, 06, 10, 14 NY) y diarias (de 17:00 a 17:00 NY), hechas con las M15 de IC.
  - +OB: última vela bajista antes de un desplazamiento alcista que, dentro de las 3 velas siguientes, CIERRA por
    encima del alto más alto de las 10 velas anteriores al OB (ruptura de estructura). -OB en espejo.
    Zona = cuerpo+mecha de la vela OB. El OB existe desde el cierre de la vela que rompe.
  - Sin mitigar: el precio no ha vuelto a tocar el borde de la zona desde que se formó. La primera vez que vuelve
    = la entrada (orden limitada en la apertura de la vela OB, borde del cuerpo). Edad máxima: 30 velas.
Stops y objetivos (dos estándares):
  "estructura": stop al otro lado del OB (bajo del +OB / alto del -OB) + colchón (spread + 10 % del ATR diario).
                Objetivos 2R, 3R y 5R. Salida por tiempo: 5 días (4h) o 10 días (diario).
  "fijo100" (solo oro, estándar del usuario 1R = 100 pips = $10): stop 100 pips, objetivos 200 / 300 / 500 pips.
Costos: spread y swap del 5 % anual por noche. Si el stop y el objetivo caen en la misma vela M15, cuenta el stop.
Filtros: sesgo diario (cierre de ayer vs media de 20 días a favor), lado (compra / venta).
    python -m fibfvg.ob_htf -> results/ob_htf.json
"""
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .pips import PIP

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz=NY)
SWAP = 0.05
AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}


def load(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    return d[["Open", "High", "Low", "Close"]]


def velas(d, tf):
    if tf == "4h":
        return d.resample("4h", offset="2h").agg(AGG).dropna()
    x = d.copy(); x.index = x.index + pd.Timedelta(hours=7)          # 17:00 NY -> 00:00: el día de trading
    x = x.resample("1D").agg(AGG).dropna(); x.index = x.index - pd.Timedelta(hours=7)
    return x


def obs(v, tf):
    """Lista de OB: (t_activo, lado, entrada, extremo)."""
    O, H, L, C, ix = v.Open.values, v.High.values, v.Low.values, v.Close.values, v.index
    dur = pd.Timedelta("4h") if tf == "4h" else pd.Timedelta("1D")
    out = []
    for i in range(10, len(v) - 3):
        if C[i] < O[i]:                                      # vela bajista -> candidata a +OB
            tope = H[i - 10:i + 1].max()
            for j in range(i + 1, i + 4):
                if C[j] > tope:
                    out.append(dict(t=ix[j] + dur, lado=1, e=O[i], ext=L[i], i=i)); break
        if C[i] > O[i]:                                      # vela alcista -> candidata a -OB
            piso = L[i - 10:i + 1].min()
            for j in range(i + 1, i + 4):
                if C[j] < piso:
                    out.append(dict(t=ix[j] + dur, lado=-1, e=O[i], ext=H[i], i=i)); break
    return out


def simular(m, t, e, stop, dr, tp, sym, t_fin, hold):
    """m: arrays M15. Entra en e (limitada) desde t; sale en stop/tp/tiempo."""
    ts, H, L, C = m
    a = np.searchsorted(ts, t.value)
    b = np.searchsorted(ts, t_fin.value)
    k_in = None
    for k in range(a, b):
        if (L[k] <= e) if dr == 1 else (H[k] >= e):
            k_in = k; break
        if (H[k] >= tp) if dr == 1 else (L[k] <= tp):      # llegó al objetivo sin tocar el OB: ya no es oportunidad
            return None
    if k_in is None: return None
    t_in = ts[k_in]
    b2 = np.searchsorted(ts, t_in + hold.value)
    px, k_out = None, None
    for k in range(k_in, min(b2, len(ts))):
        if (L[k] <= stop) if dr == 1 else (H[k] >= stop): px, k_out = stop, k; break
        if k > k_in and ((H[k] >= tp) if dr == 1 else (L[k] <= tp)): px, k_out = tp, k; break
    if px is None:
        k_out = min(b2, len(ts)) - 1
        if k_out <= k_in: return None
        px = C[k_out]
    noches = int((ts[k_out] - t_in) // (86400 * 10**9))
    risk = abs(e - stop)
    costo = SYMBOLS[sym].spread + e * SWAP / 365 * noches
    return dict(t_in=pd.Timestamp(t_in, tz="UTC").tz_convert(NY), R=(dr * (px - e) - costo) / risk,
                pips=dr * (px - e) / PIP[sym], stop_pips=risk / PIP[sym])


def st(z):
    if len(z) < 5: return dict(n=len(z))
    r = np.array([x["R"] for x in z]); h = np.array([x["mitad"] for x in z])
    eq = pk = 1.0; dd = 0.0
    for x in r: eq *= 1 + 0.0075 * x; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                gana=round(float((r > 0).mean()), 2), mitad1=round(float(r[h == 1].mean()), 3) if (h == 1).any() else None,
                mitad2=round(float(r[h == 2].mean()), 3) if (h == 2).any() else None, caida_pct=round(100 * dd, 1),
                pips_media=round(float(np.mean([x["pips"] for x in z])), 1),
                stop_pips_mediana=round(float(np.median([x["stop_pips"] for x in z]))))


def main(sym):
    d = load(sym)
    m = (d.index.as_unit("ns").asi8, d.High.values, d.Low.values, d.Close.values)
    dia = velas(d, "1D")
    sma = dia.Close.rolling(20).mean()
    sesgo = pd.Series(np.where(dia.Close > sma, 1, -1), index=dia.index).shift(1)   # conocido al empezar el día
    tr = pd.concat([dia.High - dia.Low, (dia.High - dia.Close.shift()).abs(), (dia.Low - dia.Close.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().shift(1)
    sp = SYMBOLS[sym].spread
    res = {}
    for tf in ("4h", "1D"):
        v = velas(d, tf)
        edad = pd.Timedelta("4h") * 30 if tf == "4h" else pd.Timedelta("1D") * 30
        hold = pd.Timedelta(days=5 if tf == "4h" else 10)
        ops = []
        for ob in obs(v, tf):
            k = dia.index.searchsorted(ob["t"]) - 1
            if k < 20 or np.isnan(atr.iloc[k]): continue
            dr, e = ob["lado"], ob["e"]
            sg = sesgo.iloc[k] == dr
            estandares = [("estructura", ob["ext"] - dr * (sp + 0.1 * atr.iloc[k]))]
            if sym == "XAUUSD": estandares.append(("fijo100", e - dr * 100 * PIP[sym]))
            for nombre, stop in estandares:
                risk = abs(e - stop)
                if dr * (e - stop) <= 0 or risk <= 2 * sp: continue
                for R in (2, 3, 5):
                    r2 = simular(m, ob["t"], e, stop, dr, e + dr * R * risk, sym, ob["t"] + edad, hold)
                    if r2 is None: continue
                    ops.append(dict(tf=tf, std=nombre, obj=R, lado="compra" if dr == 1 else "venta", sesgo=bool(sg),
                                    mitad=1 if r2["t_in"] < SPLIT else 2, R=r2["R"], pips=r2["pips"], stop_pips=r2["stop_pips"]))
        for nombre in ("estructura", "fijo100"):
            for R in (2, 3, 5):
                z = [x for x in ops if x["std"] == nombre and x["obj"] == R]
                if not z: continue
                for f, fn in (("todas", lambda x: True), ("compra", lambda x: x["lado"] == "compra"),
                              ("venta", lambda x: x["lado"] == "venta"), ("+sesgo", lambda x: x["sesgo"]),
                              ("compra+sesgo", lambda x: x["lado"] == "compra" and x["sesgo"]),
                              ("venta+sesgo", lambda x: x["lado"] == "venta" and x["sesgo"])):
                    res[f"{tf} {nombre} {R}R {f}"] = st([x for x in z if fn(x)])
    return res


if __name__ == "__main__":
    todo = {}
    for s in ("XAUUSD", "NAS100", "US500", "BTCUSD"):
        todo[s] = main(s)
        for k, v in todo[s].items(): print(s, k.ljust(32), v)
    json.dump(todo, open("results/ob_htf.json", "w"), indent=1, ensure_ascii=False, default=float)
