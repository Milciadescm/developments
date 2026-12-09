"""Plan "superbot" (9 dic 2026): préstamo de $5,000 a 36 cuotas (10 %, 22 % anual o 2 % mensual), pagado con otros ingresos.
Fase 1 (meses 0-36): cuenta real $5,000 con Bot 24 h (5 % con freno: BTC, S&P, Nasdaq) + oro desde $5,000 (1 % por unidad).
Fase 2 (mes 36): solo si el bot "mantiene resultados" (saldo >= $10,000 y los últimos 12 meses en ganancia):
  el saldo B3 se deposita como garantía; préstamo 3 x B3 a 36 cuotas; 2 x B3 al bot, 1 x B3 en reserva para pagar cuotas
  (si la reserva se acaba, las cuotas salen de la cuenta del bot). Si no califica, la cuenta sigue sola sin préstamo.
Resultado al año 5 (mes 60): patrimonio = garantía + cuenta + reserva - deuda pendiente.  5,000 caminos.
    python -m fibfvg.superbot -> results/superbot.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .engines import net_r
from .v2_eval import PLANS, P3, step, trades
from .herencia import gold_series

N, M = 5_000, 60


def cuota(P, anual=None, mensual=None, n=36):
    i = mensual if mensual is not None else anual / 12
    return P * i / (1 - (1 + i) ** -n), i


def tabla(P, **k):
    c, i = cuota(P, **k); s, rows = P, []
    for m in range(1, 37):
        it = s * i; cap = c - it; s -= cap
        if m % 6 == 0 or m == 1: rows.append(dict(cuota_n=m, pago=round(c, 2), interes=round(it, 2), capital=round(cap, 2), saldo=round(max(s, 0), 2)))
    return dict(cuota=round(c, 2), intereses_totales=round(c * 36 - P, 2), total_pagado=round(c * 36, 2), tabla=rows)


def main():
    out = {"plan_de_pago_5000": {"10 % anual": tabla(5_000, anual=0.10), "22 % anual": tabla(5_000, anual=0.22), "2 % mensual": tabla(5_000, mensual=0.02)}}
    for k, v in out["plan_de_pago_5000"].items(): print(k, v["cuota"], v["intereses_totales"])
    tr = [t for t in trades((8, 18)) if t.symbol in P3 and t.entry_time >= pd.Timestamp("2024-07-01", tz="UTC")]
    r = np.array([net_r(t) for t in tr]); mr = np.array([abs(t.entry - t.stop) * SYMBOLS[t.symbol].contract * 0.01 for t in tr])
    lam = len(tr) / ((tr[-1].entry_time - tr[0].entry_time).days / 30.44)
    G = gold_series(); out["escenarios"] = {}
    q = lambda a, x: round(float(np.percentile(a, x)))
    for gname, g in G.items():
        for rate in (0.10, 0.22):
            rng = np.random.default_rng(5)
            B3 = np.zeros(N); ok = np.zeros(N, bool); F = {k: np.zeros(N) for k in ("cuenta", "reserva", "deuda", "garantia", "patrimonio", "solo_sin_fase2")}
            Y = np.zeros((N, 6))
            for p in range(N):
                b, st, gi, hist12 = 5_000.0, dict(losses=0, peak=5_000.0), 0, 0.0
                res = gar = debt = 0.0; c2 = i2 = 0.0; solo = None
                for m in range(M):
                    if m == 36:
                        B3[p] = b; solo = b
                        if b >= 10_000 and b > hist12:
                            ok[p] = True; gar = b; debt = 3 * b; res = b; b = 2 * gar; st = dict(losses=0, peak=b); c2, i2 = cuota(debt, anual=rate)
                    if m == 24: hist12 = b
                    b0 = b
                    if m % 3 == 0: gi = rng.integers(0, g.shape[1] - 3)
                    rs = []
                    for _ in range(rng.poisson(lam)):
                        i = rng.integers(len(r)); rs.append(i); b = step(b, r[i], mr[i], PLANS["5 % con freno"](b, st), st)
                    if b0 >= 5_000:
                        row = 0 if b0 < 10_000 else (1 if b0 < 20_000 else 2)
                        b = max(b + b0 * g[row, gi + m % 3], 0.0); st["peak"] = max(st["peak"], b)
                    if debt > 1e-6:
                        it = debt * i2; debt -= (c2 - it)
                        if res >= c2: res -= c2
                        else: b -= (c2 - res); res = 0.0; b = max(b, 0.0)
                    if (m + 1) % 12 == 0: Y[p, (m + 1) // 12] = b
                F["cuenta"][p], F["reserva"][p], F["deuda"][p], F["garantia"][p] = b, res, max(debt, 0), gar
                F["patrimonio"][p] = gar + b + res - max(debt, 0)
            # sin fase 2 (comparación): mismos caminos de fase 1, la cuenta sigue sola; aproximado con la tasa de crecimiento de real_saldo
            key = f"{gname} | préstamo fase 2 al {int(rate*100)} %"
            d = dict(califica_pct=round(float(ok.mean() * 100), 1),
                     año3_saldo=dict(peor_p5=q(B3, 5), p10=q(B3, 10), mediana=q(B3, 50), p90=q(B3, 90), mejor_p95=q(B3, 95)),
                     por_año_cuenta_mediana={f"año {y}": q(Y[:, y], 50) for y in range(1, 4)},
                     año5_patrimonio=dict(peor_p5=q(F["patrimonio"], 5), p10=q(F["patrimonio"], 10), mediana=q(F["patrimonio"], 50), p90=q(F["patrimonio"], 90), mejor_p95=q(F["patrimonio"], 95)),
                     año5_con_fase2=dict(prestamo_mediana=q(3 * B3[ok], 50), cuota_mediana=q(np.array([cuota(3 * x, anual=rate)[0] for x in B3[ok]]), 50),
                                         patrimonio_mediana=q(F["patrimonio"][ok], 50), patrimonio_p10=q(F["patrimonio"][ok], 10), patrimonio_p90=q(F["patrimonio"][ok], 90),
                                         reserva_agotada_pct=round(float((F["reserva"][ok] <= 0).mean() * 100), 1),
                                         patrimonio_menor_que_B3_pct=round(float((F["patrimonio"][ok] < B3[ok]).mean() * 100), 1)) if ok.any() else None)
            out["escenarios"][key] = d
            print(key, json.dumps(d, ensure_ascii=False))
    json.dump(out, open("results/superbot.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
