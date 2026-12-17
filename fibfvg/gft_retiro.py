"""Cuenta GFT $100K con el Bot 24 h: ¿cuándo hacer el primer retiro para pagar el préstamo de $7,000?
Regla del usuario (9 dic 2026): no retirar cada 14 días; dejar la ganancia en la cuenta (colchón sobre el 6 % trailing)
y hacer el PRIMER retiro en el mes 10 si nuestra parte (80 %) ya es >= $3,000; si no, en el mes 12.
Comparación: retiro cada 14 días (lo que se simuló antes).  Préstamo: $7,000 al 2 % mensual, pagando $300/mes de ingresos.
Reglas GFT de fibfvg/gft.py (0.9 % por operación, 1 % flotante, 5 días rentables, 6 % trailing que se detiene en el saldo inicial).
    python -m fibfvg.gft_retiro -> results/gft_retiro.json"""
import json
import numpy as np, pandas as pd
from fibfvg import fractal24, gft
from fibfvg.prop24 import build

SIZE, SPLIT = gft.SIZE, 0.80


def deuda(meses, P=7_000.0, pago=300.0):
    s = P
    for _ in range(meses): s = s * 1.02 - pago
    return s


def regla(days, s):
    d = days[(days.index >= s) & (days.index < s + pd.DateOffset(months=12))]
    bal = peak = 0.0; prof = 0; m10 = s + pd.DateOffset(months=10)
    for day, p in d.items():
        bal += p; prof += p >= 0.005 * SIZE; peak = max(peak, bal)
        if bal <= min(peak - 0.06 * SIZE, 0.0): return dict(quemada=True, mes=None, retiro=0.0, colchon_min=None)
        if day >= m10 and SPLIT * bal >= 3_000 and prof >= 5: return dict(quemada=False, mes=10, retiro=SPLIT * bal)
    return dict(quemada=False, mes=12, retiro=SPLIT * bal if (bal > 0 and prof >= 5) else 0.0)


def main():
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build(); P = sorted([t for t in a + b if t.symbol in ("BTCUSD", "US500", "NAS100")], key=lambda t: t.entry_time)
    days, _, _ = gft.daily_pnl(P, 0.009, 0.01)
    rows = []
    for s in pd.date_range(pd.Timestamp("2024-08-01", tz="UTC"), gft.NOW - pd.DateOffset(months=12), freq="MS"):
        r = regla(days, s); c14 = gft.account(days, SPLIT, 5, None, 0.06, True, start=s, end=s + pd.DateOffset(months=12))
        dd = deuda(r["mes"] or 12)
        rows.append(dict(inicio=str(s.date()), **r, deuda_ese_mes=round(dd), salda=r["retiro"] >= dd, sobra=round(r["retiro"] - dd),
                         cada14_pagado=c14["paid"], cada14_quemada=bool(c14["breach"])))
    z = pd.DataFrame(rows)
    q = lambda x, p: round(float(np.percentile(x, p)))
    res = dict(arranques=len(z), deuda_mes10=round(deuda(10)), deuda_mes12=round(deuda(12)),
               retiro_mes10_pct=round(float((z.mes == 10).mean() * 100)), quemadas_pct=round(float(z.quemada.mean() * 100)),
               retiro=dict(peor=round(z.retiro.min()), p10=q(z.retiro, 10), mediana=q(z.retiro, 50), mejor=round(z.retiro.max())),
               salda_prestamo_pct=round(float(z.salda.mean() * 100)), sobra_mediana=q(z.sobra, 50), sobra_peor=round(z.sobra.min()),
               cada14=dict(peor=int(z.cada14_pagado.min()), mediana=q(z.cada14_pagado, 50), mejor=int(z.cada14_pagado.max())), detalle=rows)
    print({k: v for k, v in res.items() if k != "detalle"})
    for r in rows: print(r)
    json.dump(res, open("results/gft_retiro.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
