"""Lotaje (regla del 9 dic 2026): lote = riesgo en $ / (stop en pips x valor del pip con 1.00 lote), redondeado HACIA ABAJO
al paso de lote.  Si sale menos del lote mínimo, no se opera (con el mínimo se arriesgaría más de lo permitido; se muestra cuánto).
Cuentas:
- Cueto & Co. Prop: GFT $100K, 0.75 % por operación (solo operaciones de 24 h: BTC, US500, NAS100 según CLAUDE.md).
- Cueto & Co. Real (Billetera 2): empieza con $500; ejemplos $1,000 / $1,500 / $2,000.  Riesgo 0.5 % (regla de la
  Billetera 2) y, para comparar, 1 %.
Stop de ejemplo por mercado = 1 ATR diario (mediana del último año, el stop de SWING #1 / tendencia semanal / 24 velas)
y medio ATR (stop corto).  Contratos y lote mínimo de fibfvg/config.SYMBOLS: VERIFICAR en MT5 (IC y Axi) antes de operar.
    python -m fibfvg.lotaje -> results/lotaje.json"""
import json, math
import numpy as np, pandas as pd
from .config import SYMBOLS
from .pips import PIP, VALOR_PIP
from .second_return import daily, SYMS

CUENTAS = [("GFT $100K (Prop)", 100_000, (0.0075,)), ("Billetera 2 $500", 500, (0.005, 0.01)), ("Billetera 2 $1,000", 1_000, (0.005, 0.01)),
           ("Billetera 2 $1,500", 1_500, (0.005, 0.01)), ("Billetera 2 $2,000", 2_000, (0.005, 0.01))]


def lote(sym, cuenta, riesgo, stop_pips):
    sp = SYMBOLS[sym]; usd = cuenta * riesgo; por_lote = stop_pips * VALOR_PIP[sym]
    raw = usd / por_lote; l = math.floor(raw / sp.lot_step + 1e-9) * sp.lot_step; l = min(l, sp.max_lot)
    minimo = sp.min_lot * por_lote
    if l < sp.min_lot:
        return dict(lote=0.0, opera=False, riesgo_con_minimo_usd=round(minimo, 2), riesgo_con_minimo_pct=round(minimo / cuenta * 100, 2),
                    cuenta_minima=round(minimo / riesgo))
    return dict(lote=round(l, 2), opera=True, riesgo_usd=round(l * por_lote, 2), riesgo_pct=round(l * por_lote / cuenta * 100, 3))


def main():
    stops = {}
    for s in SYMS:
        x = daily(s).iloc[-260:]
        tr = pd.concat([x.High - x.Low, (x.High - x.Close.shift()).abs(), (x.Low - x.Close.shift()).abs()], axis=1).max(axis=1)
        stops[s] = round(float(tr.rolling(14).mean().median()) / PIP[s])
    res = dict(stop_1ATR_pips=stops, valor_pip=VALOR_PIP, tabla={})
    for s in SYMS:
        for nom_stop, st in (("1 ATR", stops[s]), ("1/2 ATR", round(stops[s] / 2))):
            for cn, cap, rs in CUENTAS:
                for r in rs:
                    k = f"{s} | stop {nom_stop} ({st} pips) | {cn} | {r*100:g} %"; res["tabla"][k] = lote(s, cap, r, st)
    json.dump(res, open("results/lotaje.json", "w"), indent=1, ensure_ascii=False)
    print("stop 1 ATR (pips):", stops)
    for k, v in res["tabla"].items(): print(k, v)


if __name__ == "__main__":
    main()
