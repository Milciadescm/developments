"""Mezcla para la cuenta real de $2,500 (13 dic 2026). Hipotético.

Cuenta < $5K: sin oro ni plata (regla de cuentas pequeñas). Estrategias: Bot 24 h (BTC, S&P, Nasdaq, 08-18 NY), CC-AMD Nasdaq
(sesgo W + D) y BSL BTC (barrido del alto H4 en premium + MSS M15). Periodo común jul 2024 - dic 2026.
Lotes reales: pasos de 0.01 lote desde el saldo de cada momento (fibfvg/v2_eval.step: si 0.01 lote arriesga más del tope, no opera).
Para cada combinación de riesgos (% del saldo por operación, interés compuesto):
  repetición histórica desde $2,500 (ganancia al año, peor caída, mitades) y 3,000 caminos Monte Carlo de 3 años
  (remuestreo de las operaciones al ritmo real): caída del 5 % peor, mediana y 10 % peor a 12 y 36 meses.
Se busca la combinación de menor caída que dé >= 20 % al año en la historia y en la mediana del Monte Carlo.
    python -m fibfvg.mezcla2500 -> results/mezcla2500.json
"""
import itertools
import json

import numpy as np
import pandas as pd

from . import framework
from .config import SYMBOLS
from .real_2500 import amd_trades, bot24
from .v2_eval import step

INI = pd.Timestamp("2024-07-01", tz="UTC")
FIN = pd.Timestamp("2026-12-05", tz="UTC")
SPLIT = pd.Timestamp("2025-08-19", tz="UTC")
START = 2_500
RIESGOS = [0.0, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0]


def ts(x):
    x = pd.Timestamp(x)
    return x.tz_localize("UTC") if x.tzinfo is None else x.tz_convert("UTC")


def operaciones():
    ops = [(ts(o["t"]), "B24", o["R"], o["mr"]) for o in bot24()]
    ops += [(ts(o["t"]), "AMDnas", o["R"], o["mr"]) for o in amd_trades("NAS100")]
    df, _, _, _ = framework.mercado("BTCUSDT")
    z = df[(df.tipo == "-BSL") & (df.zona == "premium") & (~df.ctrl) & df.mss.notna()]
    c = SYMBOLS["BTCUSD"].contract
    ops += [(ts(pd.Timestamp(t, tz="UTC")), "BSLbtc", m - sp / r, r * c * 0.01) for t, m, sp, r in zip(z.t, z.mss, z.sp, z.mss_r)]
    return sorted([o for o in ops if INI <= o[0] < FIN], key=lambda o: o[0])


def jugar(ops, w, start=START):
    b, pk, dd, s = start, start, 0.0, dict(losses=0, peak=start)
    for _, k, r, mr in ops:
        f = w[k] / 100
        if f == 0: continue
        b = step(b, r, mr, f, s)
        pk = max(pk, b); dd = max(dd, 1 - b / pk)
    return b, dd


def monte(ops, w, meses=36, n=3000, seed=7):
    anios = (FIN - INI).days / 365.25
    grupos = {}
    for o in ops:
        if w[o[1]] > 0: grupos.setdefault(o[1], []).append(o)
    lam = {k: len(v) / (anios * 12) for k, v in grupos.items()}
    rng = np.random.default_rng(seed)
    B = np.zeros((n, meses + 1)); B[:, 0] = START
    dds = np.zeros(n)
    for p in range(n):
        b, pk, dd, s = START, START, 0.0, dict(losses=0, peak=START)
        for m in range(meses):
            mes = []
            for k, v in grupos.items():
                mes += [v[i] for i in rng.integers(len(v), size=rng.poisson(lam[k]))]
            rng.shuffle(mes)
            for _, k, r, mr in mes:
                b = step(b, r, mr, w[k] / 100, s); pk = max(pk, b); dd = max(dd, 1 - b / pk)
            B[p, m + 1] = b
        dds[p] = dd
    h = {}
    for m in (12, 36):
        x = B[:, m]
        h[f"mes {m}"] = dict(peor_10=int(np.percentile(x, 10)), mediana=int(np.median(x)), mejor_10=int(np.percentile(x, 90)),
                             pierde_pct=round(float((x < START).mean() * 100), 1))
    return dict(hitos=h, caida_95_pct=round(float(np.percentile(dds, 95)) * 100, 1), caida_mediana_pct=round(float(np.median(dds)) * 100, 1),
                anual_mediana_pct=round(100 * ((np.median(B[:, 36]) / START) ** (1 / 3) - 1), 1))


def main():
    ops = operaciones()
    anios = (FIN - INI).days / 365.25
    a1 = (SPLIT - INI).days / 365.25; a2 = (FIN - SPLIT).days / 365.25
    m1 = [o for o in ops if o[0] < SPLIT]; m2 = [o for o in ops if o[0] >= SPLIT]
    filas = []
    for combo in itertools.product(RIESGOS, repeat=3):
        w = dict(zip(["B24", "AMDnas", "BSLbtc"], combo))
        if sum(combo) == 0: continue
        b, dd = jugar(ops, w)
        filas.append(dict(w=w, anual=100 * ((b / START) ** (1 / anios) - 1), dd=100 * dd,
                          h1=100 * ((jugar(m1, w)[0] / START) ** (1 / a1) - 1), h2=100 * ((jugar(m2, w)[0] / START) ** (1 / a2) - 1)))
    df = pd.DataFrame(filas)
    ok = df[(df.anual >= 20) & (df.h1 > 0) & (df.h2 > 0)].sort_values("dd")
    out = {"operaciones_por_anio": {k: round(sum(1 for o in ops if o[1] == k) / anios, 1) for k in ("B24", "AMDnas", "BSLbtc")}}
    ref = {"actual: Bot 24 h 0.5 %": dict(B24=0.5, AMDnas=0, BSLbtc=0),
           "Bot 24 h 2 %": dict(B24=2.0, AMDnas=0, BSLbtc=0)}
    for nom, w in ref.items():
        b, dd = jugar(ops, w)
        out[nom] = dict(riesgos=w, anual_pct=round(100 * ((b / START) ** (1 / anios) - 1), 1), caida_pct=round(100 * dd, 1),
                        final=round(b), monte_carlo=monte(ops, w))
    cands = []
    for _, f in ok.head(12).iterrows():
        mc = monte(ops, f.w)
        cands.append(dict(riesgos=f.w, anual_pct=round(f.anual, 1), caida_pct=round(f.dd, 1), mitad1_pct=round(f.h1, 1),
                          mitad2_pct=round(f.h2, 1), monte_carlo=mc))
    cands = [c for c in cands if c["monte_carlo"]["anual_mediana_pct"] >= 20]
    cands.sort(key=lambda c: c["monte_carlo"]["caida_95_pct"])
    out["mezclas_20pct"] = cands[:5]
    print(json.dumps(out, indent=1, default=str))
    json.dump(out, open("results/mezcla2500.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
