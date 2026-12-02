"""¿Puede quemarse la cuenta con VARIAS operaciones abiertas a la vez? Simulación que respeta la simultaneidad real.

Prop24 V2 (BTC, S&P, Nasdaq, entradas 08-18 NY), operaciones jul 2024 - nov 2026 con sus horas reales de entrada y salida.
Cada simulación arma 5 años pegando meses históricos al azar (bloques de 1 mes: conserva qué operaciones se solapan).
El tamaño se fija al ENTRAR con el saldo de ese momento (compuesto) y el freno; el resultado se cobra al SALIR.
Perfiles:  Conservador = 1 operación a la vez;  Estándar = sin tope (como antes: hasta una por señal y mercado).
Riesgo: 5 % y 10 % con freno (mitad tras 2 pérdidas seguidas; 1 % / 2 % si el saldo cae 20 % desde su máximo);
línea de protección del bot: se detiene si el saldo llega al 50 % del depósito.  Peor caso: todas las abiertas pierden a la vez.
    python -m fibfvg.overlap_risk -> results/overlap_risk.json
"""
import json

import numpy as np
import pandas as pd

from . import fractal24
from .engines import net_r
from .prop24 import build

N, YEARS = 4_000, 5


def trades():
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build(); fractal24.ENTRY_HOURS_NY = None
    tr = sorted([t for t in a + b if t.symbol in ("BTCUSD", "US500", "NAS100")], key=lambda t: t.entry_time)
    return [(t.entry_time, t.exit_time, net_r(t)) for t in tr]


def concurrency(tr):
    ev = sorted([(e, 1) for e, x, r in tr] + [(x, -1) for e, x, r in tr])
    c, mx = 0, 0
    for _, d in ev:
        c += d; mx = max(mx, c)
    worst = 0.0
    for i, (e, x, r) in enumerate(tr):
        cl = [rr for ee, xx, rr in tr if ee < x and xx > e]
        worst = min(worst, sum(min(0, z) for z in cl))
    return mx, round(worst, 2)


def simulate(tr, risk, low, cap, start=100_000.0, seed=1):
    t0 = tr[0][0].to_period("M")
    months = sorted({e.to_period("M") for e, _, _ in tr})
    by_m = {m: [(e - m.start_time.tz_localize("UTC"), x - e, r) for e, x, r in tr if e.to_period("M") == m] for m in months}
    span = pd.period_range(months[0], months[-1], freq="M")
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(N):
        seq = []
        for k in range(12 * YEARS):
            m = span[rng.integers(len(span))]
            base = pd.Timestamp("2030-01-01", tz="UTC") + pd.DateOffset(months=k)
            seq += [(base + off, base + off + dur, r) for off, dur, r in by_m.get(m, [])]
        seq.sort()
        b, peak, losses, open_, minb, halted, maxdd = start, start, 0, [], start, False, 0.0
        for e, x, r in seq:
            # cerrar las que terminaron antes de esta entrada
            for o in sorted([o for o in open_ if o[0] <= e]):
                b += o[1] * o[2]; losses = losses + 1 if o[2] < 0 else 0
                peak = max(peak, b); maxdd = max(maxdd, 1 - b / peak); minb = min(minb, b)
                if b <= 0.5 * start:
                    halted = True
            open_ = [o for o in open_ if o[0] > e]
            if halted:
                break
            if cap and len(open_) >= cap:
                continue
            f = low if b < 0.8 * peak else (risk / 2 if losses >= 2 else risk)
            # peor caso instantáneo: todas las abiertas + la nueva tocan el stop
            worst_now = b - sum(o[1] for o in open_) - f * b
            minb = min(minb, worst_now)
            open_.append((x, f * b, r))
        for o in sorted(open_):
            b += o[1] * o[2]
        out.append((b, minb, maxdd, halted))
    end = np.array([o[0] for o in out]); mn = np.array([o[1] for o in out]); dd = np.array([o[2] for o in out]); h = np.array([o[3] for o in out])
    return dict(saldo_5_años_mediana=int(np.median(end)), peor_10pct=int(np.percentile(end, 10)), termina_en_perdida_pct=round(float((end < start).mean() * 100), 1),
                caida_max_mediana_pct=round(float(np.median(dd) * 100), 1), caida_max_p95_pct=round(float(np.percentile(dd, 95) * 100), 1),
                caida_max_peor_pct=round(float(dd.max() * 100), 1),
                minimo_peor_caso_instantaneo_pct_del_deposito=round(float(mn.min() / start * 100), 1),
                llega_a_la_linea_del_50pct=round(float(h.mean() * 100), 2), cuenta_en_cero_pct=round(float((mn <= 0).mean() * 100), 2))


def main():
    tr = trades()
    mx, worst = concurrency(tr)
    out = dict(max_operaciones_simultaneas_historicas=mx, peor_suma_de_perdidas_simultaneas_R=worst, perfiles={})
    print("máximo simultáneas", mx, "| peor racha simultánea", worst, "R")
    for name, cap in (("Conservador (1 a la vez)", 1), ("Estándar (sin tope, como antes)", 0)):
        for label, risk, low in (("5 % con freno", 0.05, 0.01), ("10 % con freno", 0.10, 0.02)):
            k = f"{name} | {label}"
            out["perfiles"][k] = simulate(tr, risk, low, cap)
            print(k, out["perfiles"][k])
    json.dump(out, open("results/overlap_risk.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
