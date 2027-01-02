"""Validación: Prop24 V2 en una cuenta REAL de $500, ¿puede llegar a cero?  Simulación con operaciones simultáneas reales,
lote mínimo 0.01 y pasos de 0.01 (el riesgo real se redondea hacia abajo; si el % no alcanza para 0.01 lote se abre 0.01 solo si
arriesga como máximo 1.5 x el %), freno, y la línea de protección del bot (se detiene si el saldo vuelve al 50 % del depósito).
4,000 caminos de 5 años armados con meses históricos al azar.  Conservador = 1 a la vez; Estándar = sin tope.
    python -m fibfvg.real500_overlap -> results/real500_overlap.json
"""
import json

import numpy as np
import pandas as pd

from . import fractal24
from .config import SYMBOLS
from .engines import net_r
from .prop24 import build

START, N, YEARS = 500.0, 4_000, 5


def trades():
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build(); fractal24.ENTRY_HOURS_NY = None
    tr = sorted([t for t in a + b if t.symbol in ("BTCUSD", "US500", "NAS100")], key=lambda t: t.entry_time)
    return [(t.entry_time, t.exit_time, net_r(t), abs(t.entry - t.stop) * SYMBOLS[t.symbol].contract * 0.01) for t in tr]


def run(tr, risk, low, cap, seed=1):
    months = sorted({e.to_period("M") for e, *_ in tr})
    by_m = {m: [(e - m.start_time.tz_localize("UTC"), x - e, r, mr) for e, x, r, mr in tr if e.to_period("M") == m] for m in months}
    span = pd.period_range(months[0], months[-1], freq="M")
    rng = np.random.default_rng(seed); res = []
    for _ in range(N):
        seq = []
        for k in range(12 * YEARS):
            m = span[rng.integers(len(span))]
            base = pd.Timestamp("2030-01-01", tz="UTC") + pd.DateOffset(months=k)
            seq += [(base + o, base + o + d, r, mr) for o, d, r, mr in by_m.get(m, [])]
        seq.sort(key=lambda z: z[0])
        b, peak, losses, open_, minb, halted, worst = START, START, 0, [], START, False, START
        for e, x, r, mr in seq:
            for o in sorted([o for o in open_ if o[0] <= e], key=lambda z: z[0]):
                b += o[1] * o[2]; losses = losses + 1 if o[2] < 0 else 0
                peak = max(peak, b); minb = min(minb, b)
            open_ = [o for o in open_ if o[0] > e]
            if b <= 0.5 * START:
                halted = True; break
            if cap and len(open_) >= cap:
                continue
            f = low if b < 0.8 * peak else (risk / 2 if losses >= 2 else risk)
            lots = np.floor(f * b / mr) if mr > 0 else 0
            rk = lots * mr if lots >= 1 else (mr if mr <= max(0.03, 1.5 * f) * b else 0.0)
            if rk <= 0:
                continue
            worst = min(worst, b - sum(o[1] for o in open_) - rk)
            open_.append((x, rk, r))
        for o in open_:
            b += o[1] * o[2]
        res.append((b, minb, halted, worst))
    E = np.array([z[0] for z in res]); M = np.array([z[1] for z in res]); H = np.array([z[2] for z in res]); W = np.array([z[3] for z in res])
    return dict(saldo_5_años_mediana=int(np.median(E)), peor_10pct=int(np.percentile(E, 10)), termina_bajo_500_pct=round(float((E < START).mean() * 100), 1),
                saldo_minimo_peor_caso=round(float(M.min()), 2), peor_caso_instantaneo=round(float(W.min()), 2),
                bot_detenido_en_250_pct=round(float(H.mean() * 100), 2), cuenta_en_cero_pct=round(float((W <= 0).mean() * 100), 2))


def main():
    tr = trades(); out = {}
    for name, cap in (("Conservador (1 a la vez)", 1), ("Estándar (varias a la vez)", 0)):
        for label, risk, low in (("5 % con freno", 0.05, 0.01), ("10 % con freno", 0.10, 0.02)):
            k = f"{name} | {label}"; out[k] = run(tr, risk, low, cap); print(k, out[k])
    json.dump(out, open("results/real500_overlap.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
