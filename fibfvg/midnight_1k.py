"""GoldMidnight (oro, 00:00 -> 14:00 NY, regla elegida 'D5 bias+yesterday | X0 time only') en una cuenta REAL de $1,000.

El stop de emergencia está a 1 ATR diario (2R), así que 0.01 lote de oro (1 onza) arriesga ~ATR dólares (~$40-90 en 2024-26).
Lotaje desde el saldo de cada momento en pasos de 0.01; si el % pide menos de 0.01 lote se abre 0.01 solo si arriesga como
máximo el tope (1.5 x el %), si no se salta.  Planes: 1 %, 2 %, 3 %, 5 % del saldo por operación.  Historia real jul 2024 - nov 2026.
    python -m fibfvg.midnight_1k -> results/midnight_1k.json
"""
import json

import numpy as np
import pandas as pd

from .midnight import days_of, trade, SPLIT

START = 1_000.0


def main():
    days = days_of("XAUUSD")
    tr = [x for x in (trade(d, "XAUUSD", "D5 bias+yesterday", "X0 time only") for d in days) if x]
    atr_by = {d["date"]: d["atr"] for d in days}
    out = {}
    for f in (0.01, 0.02, 0.03, 0.05):
        b, peak, dd, taken, skipped, curve = START, START, 0.0, 0, 0, []
        for t in tr:
            stop_usd_001 = atr_by[t["date"]] * 1.0            # 1 ATR de stop x 1 onza (0.01 lote)
            lots = np.floor(f * b / stop_usd_001)
            risk = lots * stop_usd_001 if lots >= 1 else (stop_usd_001 if stop_usd_001 <= max(0.03, 1.5 * f) * b else 0.0)
            if risk == 0:
                skipped += 1; continue
            taken += 1
            b += risk / 2 * t["R"]                             # R = media unidad del stop (el stop completo = -2R)
            peak = max(peak, b); dd = max(dd, 1 - b / peak)
            curve.append((t["date"], b))
        s = pd.Series([c[1] for c in curve], index=pd.DatetimeIndex([pd.Timestamp(c[0]).tz_localize(None) if pd.Timestamp(c[0]).tzinfo else pd.Timestamp(c[0]) for c in curve]))
        sp = SPLIT.tz_localize(None)
        h1 = s[s.index < sp]; h2 = s[s.index >= sp]
        m = s.resample("ME").last().ffill()
        out[f"{int(f*100)} %"] = dict(final=round(b), multiplo=round(b / START, 2), peor_caida_pct=round(dd * 100, 1), operaciones=taken, saltadas=skipped,
                                     mitad1_final=round(float(h1.iloc[-1])) if len(h1) else None, mitad2_cambio=round(float(h2.iloc[-1] / h1.iloc[-1] - 1) * 100, 1) if len(h1) and len(h2) else None,
                                     meses={k.strftime("%Y-%m"): round(float(v)) for k, v in m.items()})
        print(f, {k: v for k, v in out[f"{int(f*100)} %"].items() if k != "meses"})
    r = np.array([t["R"] for t in tr])
    out["regla"] = dict(operaciones=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                        atr_mediano=round(float(np.median([d["atr"] for d in days])), 1))
    print(out["regla"])
    json.dump(out, open("results/midnight_1k.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
