"""Dos inversiones al mismo tiempo (decisión del 9 dic 2026), medidas por periodos de 3, 6, 9 y 12 meses:
  1) Billetera 2 (cuenta real): bot CC-R1 Escalera (fibfvg/fase1.run_bot, escalera + freno), saldos $500 / $1,000 / $1,500.
  2) Fondeo: bot CC-P1 Prop24 V2 (08-18 NY) en GFT Instant Premium $100K ($760), reglas exactas de fibfvg/gft.py
     (0.9 % por operación, 1 % flotante, 5 días rentables por pago, 6 % trailing, 80 % para nosotros, pago cada 14 días).
Arranques en cada mes disponible; por horizonte: mediana, 10 % peor, peor, y % de arranques en pérdida / cuentas quemadas.
Agregar cuentas: las cuentas de fondeo con el mismo bot se mueven juntas (si una se quema, se queman todas): N cuentas = N x.
    python -m fibfvg.dos_inversiones -> results/dos_inversiones.json"""
import json
import numpy as np, pandas as pd
from fibfvg import fractal24, gft
from fibfvg.prop24 import build
from fibfvg.fase1 import data_bot, run_bot

H = (3, 6, 9, 12); FEE = 760


def q(a):
    a = np.asarray(a, float)
    return dict(mediana=round(float(np.median(a))), p10=round(float(np.percentile(a, 10))), peor=round(float(a.min())), mejor=round(float(a.max())))


def main():
    res = {"real": {}, "gft": {}}
    df = data_bot()
    for cap in (500, 1000, 1500):
        for h in H:
            fins = []
            for m in pd.date_range(df.index[0], df.index[-1] - pd.DateOffset(months=h), freq="MS"):
                c, _ = run_bot(df[(df.index >= m) & (df.index < m + pd.DateOffset(months=h))], cap, True, True); fins.append(c.iloc[-1])
            res["real"][f"${cap:,} | {h} meses"] = q(fins) | dict(arranques=len(fins), en_perdida_pct=round(float((np.array(fins) < cap).mean() * 100)))
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build(); P = sorted([t for t in a + b if t.symbol in ("BTCUSD", "US500", "NAS100")], key=lambda t: t.entry_time)
    days, _, _ = gft.daily_pnl(P, 0.009, 0.01); fractal24.ENTRY_HOURS_NY = None
    for h in H:
        paid, burn, npay = [], 0, []
        for s in pd.date_range(pd.Timestamp("2024-08-01", tz="UTC"), gft.NOW - pd.DateOffset(months=h), freq="MS"):
            r = gft.account(days, 0.8, 5, None, 0.06, True, start=s, end=s + pd.DateOffset(months=h)); paid.append(r["paid"]); npay.append(r["payouts"]); burn += bool(r["breach"])
        paid = np.array(paid)
        res["gft"][f"{h} meses"] = q(paid) | dict(arranques=len(paid), neto_mediana=round(float(np.median(paid) - FEE)), sin_pago_pct=round(float((paid == 0).mean() * 100)),
                                                  quemadas_pct=round(burn / len(paid) * 100), pagos_mediana=float(np.median(npay)), recupera_fee_pct=round(float((paid >= FEE).mean() * 100)))
    json.dump(res, open("results/dos_inversiones.json", "w"), indent=1, ensure_ascii=False)
    for k, v in res["real"].items(): print("REAL", k, v)
    for k, v in res["gft"].items(): print("GFT ", k, v)


if __name__ == "__main__":
    main()
