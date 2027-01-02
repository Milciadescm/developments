"""Préstamo de $5,000 al 2 % mensual (24 % anual), 36 cuotas fijas, con abonos extra al capital cada 4 meses ($300 o $500)
(la cuota no cambia; el préstamo termina antes).  Totales por cuatrimestre y por año.
Inversión: cuenta real $4,000 con Bot 24 h (5 % con freno: BTC, S&P, Nasdaq) + oro cuando la cuenta pase de $5,000;
cuenta de fondeo GFT $100K ($760) con el mismo bot (pagos de results/dos_inversiones.json).  5,000 caminos, 5 años.
    python -m fibfvg.prestamo -> results/prestamo.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .engines import net_r
from .v2_eval import PLANS, P3, step, trades
from .herencia import gold_series

P, I, NC = 5_000.0, 0.02, 36
C = P * I / (1 - (1 + I) ** -NC)


def plan(extra):
    s, rows = P, []
    for m in range(1, NC + 1):
        if s <= 0.005: break
        it = s * I; pago = min(C, s + it); cap = pago - it; s -= cap
        ex = min(extra, s) if (m % 4 == 0 and extra) else 0.0; s -= ex
        rows.append(dict(mes=m, cuota=pago, interes=it, capital=cap, abono=ex, saldo=s))
    df = pd.DataFrame(rows)
    agg = lambda g: [dict(periodo=int(k), cuotas=round(x.cuota.sum(), 2), intereses=round(x.interes.sum(), 2), capital_en_cuotas=round(x.capital.sum(), 2),
                          abonos=round(x.abono.sum(), 2), total_pagado=round(x.cuota.sum() + x.abono.sum(), 2), saldo_final=round(x.saldo.iloc[-1], 2))
                     for k, x in df.groupby(g)]
    return dict(cuota=round(C, 2), meses=len(df), intereses_totales=round(df.interes.sum(), 2), total_pagado=round(df.cuota.sum() + df.abono.sum(), 2),
                por_cuatrimestre=agg((df.mes - 1) // 4 + 1), por_año=agg((df.mes - 1) // 12 + 1))


def main():
    out = {"prestamo": {f"abono ${e} cada 4 meses": plan(e) for e in (0, 300, 500)}}
    for k, v in out["prestamo"].items(): print(k, v["cuota"], v["meses"], v["intereses_totales"], v["total_pagado"])
    tr = [t for t in trades((8, 18)) if t.symbol in P3 and t.entry_time >= pd.Timestamp("2024-07-01", tz="UTC")]
    r = np.array([net_r(t) for t in tr]); mr = np.array([abs(t.entry - t.stop) * SYMBOLS[t.symbol].contract * 0.01 for t in tr])
    lam = len(tr) / ((tr[-1].entry_time - tr[0].entry_time).days / 30.44)
    G = gold_series(); G["sin oro"] = None; out["cuenta_real_4000"] = {}
    q = lambda a, x: round(float(np.percentile(a, x)))
    for gname, g in G.items():
        rng = np.random.default_rng(3); B = np.zeros((5_000, 61)); B[:, 0] = 4_000
        for p in range(5_000):
            b, st, gi = 4_000.0, dict(losses=0, peak=4_000.0), 0
            for m in range(60):
                b0 = b
                if g is not None and m % 3 == 0: gi = rng.integers(0, g.shape[1] - 3)
                for _ in range(rng.poisson(lam)):
                    i = rng.integers(len(r)); b = step(b, r[i], mr[i], PLANS["5 % con freno"](b, st), st)
                if g is not None and b0 >= 5_000:
                    row = 0 if b0 < 10_000 else (1 if b0 < 20_000 else 2)
                    b = max(b + b0 * g[row, gi + m % 3], 0.0); st["peak"] = max(st["peak"], b)
                B[p, m + 1] = b
        out["cuenta_real_4000"][gname] = {f"mes {m}": dict(peor_p5=q(B[:, m], 5), p10=q(B[:, m], 10), mediana=q(B[:, m], 50), p90=q(B[:, m], 90),
                                                           mejor_p95=q(B[:, m], 95), en_perdida_pct=round(float((B[:, m] < 4_000).mean() * 100), 1))
                                          for m in (4, 8, 12, 24, 36, 48, 60)}
        print(gname, {k: (v["peor_p5"], v["mediana"], v["mejor_p95"], v["en_perdida_pct"]) for k, v in out["cuenta_real_4000"][gname].items()})
    out["gft_1_cuenta"] = json.load(open("results/dos_inversiones.json"))["gft"]
    json.dump(out, open("results/prestamo.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
