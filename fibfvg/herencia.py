"""Plan herencia (9 dic 2026): cuenta real de $5,000 con el Bot 24 h (perfil real 5 % con freno: BTC, S&P, Nasdaq)
+ oro desde $5,000 (bot Posiciones Oro, 1 % por unidad, lote mínimo 0.01 aunque arriesgue más con saldo chico).
Dos formas de fondear los $5,000:
  A) préstamo bancario de $5,000, interés $250/mes (5 % mensual sobre lo que se debe) pagado de tu bolsillo, no de la cuenta;
     cada fin de año se retira de la cuenta todo lo que pase de $5,000 y se abona al capital, hasta saldar el préstamo;
  B) $5,000 de la herencia, sin préstamo (sin intereses ni abonos).
Oro: rendimientos mensuales del bot de oro (bloques de 3 meses) según el saldo ($5K / $10K / $20K, el lote mínimo pesa más con poco saldo);
escenarios "oro como 2024-26", "oro 20 años (2006-26)" y "sin oro". 5,000 caminos, 5 años.
    python -m fibfvg.herencia -> results/herencia.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .engines import net_r, load
from .v2_eval import PLANS, P3, step, trades
from .plan1k import month_returns, hold_gold
from .longhold import load_long

N, M, START, LOAN, INT = 5_000, 60, 5_000.0, 5_000.0, 0.05


def gold_series():
    d = load("data/XAUUSD_D1.csv")
    src = {"oro como 2024-26": (hold_gold(d[d.index >= pd.Timestamp("2024-01-01", tz="UTC")], "2024-01-01"), "2024-01-01"),
           "oro 20 años": (hold_gold(load_long("XAUUSD"), "2006-01-01"), "2006-01-01")}
    out = {}
    for k, (tr, st) in src.items():
        out[k] = np.array([month_returns(tr, cap, 0.01, pd.Timestamp(st, tz="UTC"))[0].values for cap in (5_000, 10_000, 20_000)])
    return out


def main():
    tr = [t for t in trades((8, 18)) if t.symbol in P3 and t.entry_time >= pd.Timestamp("2024-07-01", tz="UTC")]
    r = np.array([net_r(t) for t in tr]); mr = np.array([abs(t.entry - t.stop) * SYMBOLS[t.symbol].contract * 0.01 for t in tr])
    lam = len(tr) / ((tr[-1].entry_time - tr[0].entry_time).days / 30.44)
    G = gold_series(); G["sin oro"] = None
    res = {}
    for gname, g in G.items():
        for fin in ("A préstamo $5,000", "B herencia $5,000"):
            rng = np.random.default_rng(7)
            bal = np.zeros((N, M + 1)); debt = np.zeros((N, M + 1)); paid = np.zeros((N, M + 1)); abono = np.zeros((N, 6))
            for p in range(N):
                b, st = START, dict(losses=0, peak=START); dl = LOAN if fin.startswith("A") else 0.0; ip = 0.0; gi = 0
                debt[p, 0] = dl
                for m in range(M):
                    b0 = b
                    if g is not None and m % 3 == 0: gi = rng.integers(0, g.shape[1] - 3)
                    for _ in range(rng.poisson(lam)):
                        i = rng.integers(len(r)); b = step(b, r[i], mr[i], PLANS["5 % con freno"](b, st), st)
                    if g is not None and b0 >= 5_000:
                        row = 0 if b0 < 10_000 else (1 if b0 < 20_000 else 2)
                        b = max(b + b0 * g[row, gi + m % 3], 0.0); st["peak"] = max(st["peak"], b)
                    ip += dl * INT
                    if (m + 1) % 12 == 0 and dl > 0 and b > 5_000:
                        a = min(b - 5_000, dl); b -= a; dl -= a; abono[p, (m + 1) // 12] = a; st["peak"] = b
                    bal[p, m + 1], debt[p, m + 1], paid[p, m + 1] = b, dl, ip
            q = lambda a, x: round(float(np.percentile(a, x)))
            yrs = {}
            for y in range(1, 6):
                k = 12 * y; net = bal[:, k] - debt[:, k] - paid[:, k] - (0 if fin.startswith("A") else START)  # ganancia neta tuya
                yrs[f"año {y}"] = dict(cuenta_mediana=q(bal[:, k], 50), cuenta_p10=q(bal[:, k], 10), cuenta_p90=q(bal[:, k], 90),
                                       deuda_mediana=q(debt[:, k], 50), prestamo_saldado_pct=round(float((debt[:, k] == 0).mean() * 100), 1) if fin.startswith("A") else None,
                                       intereses_pagados_mediana=q(paid[:, k], 50), abono_del_año_mediana=q(abono[:, y], 50),
                                       neto_mediana=q(net, 50), neto_p10=q(net, 10), neto_en_contra_pct=round(float((net < 0).mean() * 100), 1))
            y1 = bal[:, 12] + abono[:, 1]
            res[f"{gname} | {fin}"] = dict(años=yrs, año1_antes_de_abono=dict(llega_10k_pct=round(float((y1 >= 10_000).mean() * 100), 1),
                                           sobre_5k_pct=round(float((y1 > 5_000).mean() * 100), 1), bajo_2500_pct=round(float((y1 < 2_500).mean() * 100), 1),
                                           mediana=q(y1, 50)))
            print(gname, "|", fin, json.dumps(res[f"{gname} | {fin}"]["año1_antes_de_abono"]),
                  [(v["cuenta_mediana"], v["deuda_mediana"], v["prestamo_saldado_pct"], v["intereses_pagados_mediana"], v["neto_mediana"], v["neto_p10"], v["neto_en_contra_pct"]) for v in yrs.values()])
    json.dump(res, open("results/herencia.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
