"""Pruebas de simetría de Prop24 V2 (entradas 08-18 NY): ¿la ventaja sobrevive a transformaciones que no deberían importar?

1. ESPEJO: el gráfico "dado vuelta" en escala logarítmica, P' = c² / P (c = precio mediano de cada mercado). Una subida
   de +x % se vuelve una bajada de -x %; las compras se vuelven ventas.  Si la regla es de verdad simétrica, debería
   ganar parecido en el espejo.  También: compras contra ventas en los datos reales.
2. ESCALA: la misma regla en otros marcos de tiempo: diario (señal A), 4 horas (señal B, la actual) y 1 hora (nueva).
Mitades: antes / después del 19 ago 2025.  Solo BTC, S&P, Nasdaq (cartera Prop) y los 5 mercados.
    python -m fibfvg.symmetry -> results/symmetry.json
"""
import json

import numpy as np
import pandas as pd

from . import engines, fractal24, intraday24, levels
from .config import SYMBOLS
from .engines import net_r
from .levels import load_sym
from .prop24 import build

SPLIT = pd.Timestamp("2025-08-19", tz="UTC")
P3 = ("BTCUSD", "US500", "NAS100")
_orig_load = engines.load


def mirrored_load(path):
    d = _orig_load(path)
    c = float(d.Close.median())
    k = c * c
    return pd.DataFrame(dict(Open=k / d.Open, High=k / d.Low, Low=k / d.High, Close=k / d.Close), index=d.index)


def stats(tr):
    r = np.array([net_r(t) for t in tr])
    if len(r) < 5:
        return dict(n=len(r))
    m1 = [net_r(t) for t in tr if t.entry_time < SPLIT]; m2 = [net_r(t) for t in tr if t.entry_time >= SPLIT]
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                aciertos=round(float((r > 0).mean() * 100)), mitad1=round(float(np.mean(m1)), 3) if m1 else None,
                mitad2=round(float(np.mean(m2)), 3) if m2 else None, suma_R=round(float(r.sum()), 1))


def block(tr):
    p3 = [t for t in tr if t.symbol in P3]
    return {"3 mercados": stats(p3), "5 mercados": stats(tr),
            "compras (3 mercados)": stats([t for t in p3 if t.direction > 0]), "ventas (3 mercados)": stats([t for t in p3 if t.direction < 0])}


def v2(extra_h1=False):
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build()
    out = dict(diario=a, h4=b)
    if extra_h1:
        data = {s: load_sym(s) for s in SYMBOLS}
        out["h1"] = [t for s, (d, h) in data.items() for t in fractal24.engine(s, d, h, "H1", "S1 Fib 1.0", "X4 time only")]
    fractal24.ENTRY_HOURS_NY = None
    return out


def main():
    out = {}
    real = v2(extra_h1=True)
    out["real (V2)"] = block(real["diario"] + real["h4"])
    # espejo
    for mod in (engines, intraday24, levels):
        mod.load = mirrored_load
    try:
        mir = v2()
    finally:
        for mod in (engines, intraday24, levels):
            mod.load = _orig_load
    out["espejo (V2 en el gráfico invertido)"] = block(mir["diario"] + mir["h4"])
    # escala
    out["escala"] = {"diario (señal A)": block(real["diario"]), "4 horas (señal B)": block(real["h4"]), "1 hora (nueva)": block(real["h1"])}
    for k, v in out.items():
        if k == "escala":
            for kk, vv in v.items():
                print("ESCALA", kk, json.dumps(vv, ensure_ascii=False))
        else:
            print(k, json.dumps(v, ensure_ascii=False))
    json.dump(out, open("results/symmetry.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
