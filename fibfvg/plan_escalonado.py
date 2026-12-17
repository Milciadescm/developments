"""Plan escalonado (9 dic 2026), 5 años desde enero 2027.
Año 1: préstamo 1 de $7,000 (2 % mensual, 36 cuotas) = 1 cuenta GFT $100K ($760) + cuenta real $6,240.
  Se paga $300/mes; la cuenta GFT hace su primer retiro en el mes 10 (o 12) y salda el préstamo 1.
Mes 12: préstamo 2 (2 % mensual), se compran 1 o 2 cuentas GFT más y el resto va a la cuenta real.
  Se paga $300/mes; en el mes 22 los retiros GFT saldan el préstamo 2.  Desde entonces los retiros GFT quedan como efectivo.
Cuenta real: Bot 24 h 5 % con freno (BTC, S&P, Nasdaq) + oro desde $5,000 (escenario prudente: oro 2006-2026).
GFT: cada año cada cuenta paga un monto sacado de los 16 retiros históricos de 12 meses (results/gft_retiro.json);
  todas las cuentas sacan el MISMO año (se mueven juntas).  Prueba de estrés: además, 10 % de probabilidad por año de que
  todas las cuentas se quemen (se pierden y no se recompran).  5,000 caminos.
    python -m fibfvg.plan_escalonado -> results/plan_escalonado.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .engines import net_r
from .v2_eval import PLANS, P3, step, trades
from .herencia import gold_series

N, M, FEE, PAGO = 5_000, 60, 760.0, 300.0
PLANES = {"A) préstamo 2 de $10,000: +1 GFT, $9,240 a la real": (10_000, 1),
          "B) préstamo 2 de $10,000: +2 GFT, $8,480 a la real": (10_000, 2),
          "C) préstamo 2 de $7,900: +2 GFT, $6,380 a la real": (7_900, 2)}


def main():
    tr = [t for t in trades((8, 18)) if t.symbol in P3 and t.entry_time >= pd.Timestamp("2024-07-01", tz="UTC")]
    r = np.array([net_r(t) for t in tr]); mr = np.array([abs(t.entry - t.stop) * SYMBOLS[t.symbol].contract * 0.01 for t in tr])
    lam = len(tr) / ((tr[-1].entry_time - tr[0].entry_time).days / 30.44)
    g = gold_series()["oro 20 años"]
    retiros = np.array([x["retiro"] for x in json.load(open("results/gft_retiro.json"))["detalle"]])
    q = lambda a, x: round(float(np.percentile(a, x)))
    out = {}
    for estres in (False, True):
        for nombre, (L2, extra) in PLANES.items():
            rng = np.random.default_rng(21)
            REAL = np.zeros((N, 6)); CASH = np.zeros((N, 6)); DEBT = np.zeros((N, 6)); PAY = np.zeros((N, 6)); L2ok = np.zeros(N, bool); NG = np.zeros((N, 6))
            for p in range(N):
                b, st, gi = 6_240.0, dict(losses=0, peak=6_240.0), 0
                d1, d2, cash, pagado, cuentas, vivas = 7_000.0, 0.0, 0.0, 0.0, 1, True
                anual = rng.choice(retiros, 6)
                for m in range(M):
                    if m % 3 == 0: gi = rng.integers(0, g.shape[1] - 3)
                    if m == 12:
                        d2 = L2; cuentas += extra if vivas else 0; b += L2 - extra * FEE; st["peak"] = max(st["peak"], b)
                        if not vivas: b += extra * FEE  # sin cuentas vivas no se compran: todo a la real
                    b0 = b
                    for _ in range(rng.poisson(lam)):
                        i = rng.integers(len(r)); b = step(b, r[i], mr[i], PLANS["5 % con freno"](b, st), st)
                    if b0 >= 5_000:
                        row = 0 if b0 < 10_000 else (1 if b0 < 20_000 else 2)
                        b = max(b + b0 * g[row, gi + m % 3], 0.0); st["peak"] = max(st["peak"], b)
                    pg = PAGO
                    for k in ("d1", "d2"):
                        v = d1 if k == "d1" else d2
                        if v > 0:
                            v = v * 1.02; x = min(pg, v); v -= x; pg -= x; pagado += x
                            if k == "d1": d1 = v
                            else: d2 = v
                    if estres and m % 12 == 0 and vivas and rng.random() < 0.10: vivas = False; cuentas = 0
                    y = m // 12
                    # retiros: cuenta 1 en los meses 10, 22, 34...; cuentas nuevas en 22, 34...
                    if vivas and (m + 1) % 12 == 10:
                        n_pag = 1 if m < 12 else cuentas
                        cash += n_pag * anual[y]
                    for k in ("d1", "d2"):
                        v = d1 if k == "d1" else d2
                        if v > 0 and cash > 0:
                            x = min(cash, v); cash -= x; v -= x
                            if k == "d1": d1 = v
                            else: d2 = v
                    if m == 21: L2ok[p] = d2 <= 0.5
                    if (m + 1) % 12 == 0:
                        k = (m + 1) // 12; REAL[p, k], CASH[p, k], DEBT[p, k], PAY[p, k], NG[p, k] = b, cash, d1 + d2, pagado, cuentas
            key = f"{nombre}{' | ESTRÉS 10 %/año de quemar todas' if estres else ''}"
            out[key] = dict(salda_prestamo2_mes22_pct=round(float(L2ok.mean() * 100), 1),
                            años={f"año {k}": dict(real_p5=q(REAL[:, k], 5), real_medio=q(REAL[:, k], 50), real_p95=q(REAL[:, k], 95),
                                                   efectivo_gft_medio=q(CASH[:, k], 50), deuda_media=q(DEBT[:, k], 50), deuda_p95=q(DEBT[:, k], 95),
                                                   pagado_de_bolsillo=q(PAY[:, k], 50), cuentas_gft_medio=q(NG[:, k], 50),
                                                   patrimonio_p5=q(REAL[:, k] + CASH[:, k] - DEBT[:, k], 5), patrimonio_medio=q(REAL[:, k] + CASH[:, k] - DEBT[:, k], 50),
                                                   patrimonio_p95=q(REAL[:, k] + CASH[:, k] - DEBT[:, k], 95)) for k in range(1, 6)})
            print(key, out[key]["salda_prestamo2_mes22_pct"], {k: (v["real_medio"], v["efectivo_gft_medio"], v["deuda_media"], v["patrimonio_p5"], v["patrimonio_medio"], v["patrimonio_p95"]) for k, v in out[key]["años"].items()})
    json.dump(out, open("results/plan_escalonado.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
