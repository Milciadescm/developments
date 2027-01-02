"""Libro de operaciones para inversionistas: todas las operaciones del backtest de cada bot aprobado, con fecha y hora.
  Prop24 V2 (BTC, S&P 500, Nasdaq 100; entradas 08-18 NY): cada operación jul 2024 - nov 2026 (hora de Nueva York),
     R neto, resultado en una cuenta GFT de $100K al 0.9 % (solo las que caben con una operación a la vez).
  Hold oro y plata (Billetera 2, salida chandelier, 2006-2026): resumen por año.
    python -m fibfvg.backtest_book -> results/backtest_book.json
"""
import json

import numpy as np
import pandas as pd

from . import fractal24
from .engines import net_r
from .prop24 import build

NY = "America/New_York"


def v2_trades():
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build(); fractal24.ENTRY_HOURS_NY = None
    tr = sorted([(t, "A diaria" if t in a else "B 4 horas") for t in a + b if t.symbol in ("BTCUSD", "US500", "NAS100")], key=lambda z: z[0].entry_time)
    rows, last_exit = [], None
    for t, kind in tr:
        one = last_exit is None or t.entry_time >= last_exit
        if one:
            last_exit = t.exit_time
        r = net_r(t)
        rows.append(dict(entrada=t.entry_time.tz_convert(NY).strftime("%Y-%m-%d %H:%M"), salida=t.exit_time.tz_convert(NY).strftime("%Y-%m-%d %H:%M"),
                         mercado={"BTCUSD": "BTC", "US500": "S&P 500", "NAS100": "Nasdaq 100"}[t.symbol], senal=kind,
                         direccion="Compra" if t.direction > 0 else "Venta", R=round(r, 2), gft=one, usd_gft=round(r * 900) if one else 0))
    return rows


def hold_by_year():
    from .plans import position_engine
    from .swaps import with_swaps
    from .longhold import load_long
    out = {}
    for s in ("XAUUSD", "XAGUSD"):
        for t in with_swaps(position_engine(s, load_long(s), "P2 chandelier", start="2006-01-01")):
            y = t.entry_time.year
            o = out.setdefault(y, dict(n=0, R=0.0, gan=0))
            o["n"] += 1; o["R"] += net_r(t); o["gan"] += net_r(t) > 0
    return [dict(año=y, operaciones=v["n"], R=round(v["R"], 1), aciertos=round(v["gan"] / v["n"] * 100)) for y, v in sorted(out.items())]


def main():
    v2 = v2_trades()
    hold = hold_by_year()
    json.dump(dict(prop24_v2=v2, hold_oro_plata_por_año=hold), open("results/backtest_book.json", "w"), indent=1, ensure_ascii=False)
    r = np.array([x["R"] for x in v2]); g = [x for x in v2 if x["gft"]]
    print(len(v2), "operaciones V2;", len(g), "caben en GFT; suma R", round(r.sum(), 1), "; GFT $", sum(x["usd_gft"] for x in g))
    print(hold)


if __name__ == "__main__":
    main()
