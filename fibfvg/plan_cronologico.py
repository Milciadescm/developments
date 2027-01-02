"""Plan escalonado contado en orden cronológico (mes a mes en los hitos), opciones B y C de fibfvg/plan_escalonado.py.
Hitos: mes 0 (préstamo 1), mes 10 (primer retiro GFT -> salda préstamo 1), mes 12 (préstamo 2 + cuentas nuevas + inyección),
mes 22 (retiros GFT -> salda préstamo 2), mes 24, 36, 48, 60.
En cada hito: cuenta real, préstamos, retiros GFT cobrados (acumulado), usados en préstamos, efectivo GFT, pagado de bolsillo
(cuotas $310-$392 según el préstamo vigente, mínimo $300), costo de cuentas GFT y patrimonio = real + efectivo - deudas.
Mismos supuestos: escenario prudente (oro 2006-2026), retiros GFT históricos iguales para todas las cuentas, 5,000 caminos.
    python -m fibfvg.plan_cronologico -> results/plan_cronologico.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .engines import net_r
from .v2_eval import PLANS, P3, step, trades
from .herencia import gold_series

N, M, FEE = 5_000, 60, 760.0
PLANES = {"B) préstamo 2 de $10,000 + 2 GFT": (10_000, 2), "C) préstamo 2 de $7,900 + 2 GFT": (7_900, 2)}
HITOS = [("mes 0: préstamo 1 $7,000 -> 1 GFT + real $6,240", 0), ("mes 10: primer retiro GFT, se salda préstamo 1", 10),
         ("mes 12: fin del año 1 (antes del préstamo 2)", 12), ("mes 12: préstamo 2, 2 GFT nuevas, inyección a la real", 12.5),
         ("mes 22: retiros de las 3 GFT, se salda préstamo 2", 22), ("mes 24: fin del año 2", 24), ("mes 36: fin del año 3", 36),
         ("mes 48: fin del año 4", 48), ("mes 60: fin del año 5", 60)]
CAMPOS = ("real", "prestamo1", "prestamo2", "gft_cobrado", "gft_a_prestamos", "efectivo_gft", "bolsillo", "costo_cuentas", "cuentas", "patrimonio")


def cuota(P): return P * 0.02 / (1 - 1.02 ** -36)


def main():
    tr = [t for t in trades((8, 18)) if t.symbol in P3 and t.entry_time >= pd.Timestamp("2024-07-01", tz="UTC")]
    r = np.array([net_r(t) for t in tr]); mr = np.array([abs(t.entry - t.stop) * SYMBOLS[t.symbol].contract * 0.01 for t in tr])
    lam = len(tr) / ((tr[-1].entry_time - tr[0].entry_time).days / 30.44)
    g = gold_series()["oro 20 años"]
    retiros = np.array([x["retiro"] for x in json.load(open("results/gft_retiro.json"))["detalle"]])
    out = {}
    for nombre, (L2, extra) in PLANES.items():
        rng = np.random.default_rng(21); S = {h: {c: np.zeros(N) for c in CAMPOS} for _, h in HITOS}
        for p in range(N):
            v = dict(real=6_240.0, prestamo1=7_000.0, prestamo2=0.0, gft_cobrado=0.0, gft_a_prestamos=0.0, efectivo_gft=0.0, bolsillo=0.0,
                     costo_cuentas=FEE, cuentas=1)
            st, gi = dict(losses=0, peak=6_240.0), 0; anual = rng.choice(retiros, 6)
            snap = lambda h: [S[h][c].__setitem__(p, v[c] if c != "patrimonio" else v["real"] + v["efectivo_gft"] - v["prestamo1"] - v["prestamo2"]) for c in CAMPOS]
            snap(0)
            for m in range(M):
                if m == 12:
                    v["prestamo2"] = L2; v["cuentas"] += extra; v["costo_cuentas"] += extra * FEE; v["real"] += L2 - extra * FEE
                    st["peak"] = max(st["peak"], v["real"]); snap(12.5)
                b = b0 = v["real"]
                if m % 3 == 0: gi = rng.integers(0, g.shape[1] - 3)
                for _ in range(rng.poisson(lam)):
                    i = rng.integers(len(r)); b = step(b, r[i], mr[i], PLANS["5 % con freno"](b, st), st)
                if b0 >= 5_000:
                    row = 0 if b0 < 10_000 else (1 if b0 < 20_000 else 2)
                    b = max(b + b0 * g[row, gi + m % 3], 0.0); st["peak"] = max(st["peak"], b)
                v["real"] = b
                for k, P0 in (("prestamo1", 7_000.0), ("prestamo2", L2)):     # cuota del mes, de tu bolsillo
                    if v[k] > 0:
                        v[k] *= 1.02; x = min(max(cuota(P0), 300.0), v[k]); v[k] -= x; v["bolsillo"] += x
                if (m + 1) % 12 == 10:                                            # retiro anual GFT
                    n_pag = 1 if m < 12 else v["cuentas"]; x = n_pag * anual[m // 12]; v["gft_cobrado"] += x; v["efectivo_gft"] += x
                for k in ("prestamo1", "prestamo2"):                              # el efectivo GFT salda préstamos
                    if v[k] > 0 and v["efectivo_gft"] > 0:
                        x = min(v["efectivo_gft"], v[k]); v[k] -= x; v["efectivo_gft"] -= x; v["gft_a_prestamos"] += x
                if m + 1 in (10, 12, 22, 24, 36, 48, 60): snap(m + 1)
        q = lambda a, x: round(float(np.percentile(a, x)))
        out[nombre] = [dict(hito=t, **{c: q(S[h][c], 50) for c in CAMPOS if c != "patrimonio"},
                            patrimonio_p5=q(S[h]["patrimonio"], 5), patrimonio_medio=q(S[h]["patrimonio"], 50), patrimonio_p95=q(S[h]["patrimonio"], 95),
                            real_p5=q(S[h]["real"], 5), real_p95=q(S[h]["real"], 95)) for t, h in HITOS]
        print(nombre)
        for row in out[nombre]: print(" ", row)
    json.dump(out, open("results/plan_cronologico.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
