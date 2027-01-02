"""Balance de estrategias: cuánto riesgo darle a cada una para ganar más sin pasar los límites (13 dic 2026). Hipotético.

Se juntan las operaciones reales del backtest de cada estrategia (jul 2024 - dic 2026, periodo común):
  B24     Bot 24 h, BTC + S&P + Nasdaq, entradas 08-18 NY (aprobado)
  B24oro  el mismo Bot 24 h en oro          B24plata  en plata
  AMDnas  CC-AMD Nasdaq con sesgo W + D      AMDoro    CC-AMD oro con sesgo W + D
  BSLbtc  barrido del alto H4 en premium + MSS M15, BTC (fibfvg/framework.py)
  ORIoro  compra en el regreso al OB/RB/FVG H4 en discount, oro (fibfvg/vuelta.py, solo la compra)
Cada combinación de riesgos (% del saldo por operación) se juega en orden de tiempo con interés compuesto y se mide:
  ganancia al año, peor caída, peor día (suma de las pérdidas de un mismo día), las dos mitades (división 2025-08-19),
  t de los meses, y la caída del 5 % de los peores caminos en 2,000 remuestreos (Monte Carlo).
Dos carteras:
  Prop (GFT $100K): solo B24, AMDnas, BSLbtc (operaciones de menos de 24 h, BTC/S&P/Nasdaq);
    límites: caída histórica < 5 %, Monte Carlo 95 % < 6 %, peor día < 3 %.
  Real (Billetera 2, >= $5K): todas; límite: Monte Carlo 95 % < 10 % (stop duro de la Billetera 2).
Aviso: escoger riesgos con los mismos datos favorece el pasado; por eso se usan pasos gruesos y se piden las dos mitades.
    python -m fibfvg.balance -> results/balance.json
"""
import itertools
import json

import numpy as np
import pandas as pd

from . import framework, vuelta
from .engines import net_r
from .real_2500 import amd_trades
from .v2_eval import trades

INI = pd.Timestamp("2024-07-01", tz="UTC")
FIN = pd.Timestamp("2026-12-05", tz="UTC")
SPLIT = pd.Timestamp("2025-08-19", tz="UTC")
PASOS = [0.0, 0.25, 0.5, 0.75, 1.0]


def ts(x):
    x = pd.Timestamp(x)
    return x.tz_localize("UTC") if x.tzinfo is None else x.tz_convert("UTC")


def flujos():
    f = {}
    tr = trades((8, 18))
    for nom, syms in (("B24", ("BTCUSD", "US500", "NAS100")), ("B24oro", ("XAUUSD",)), ("B24plata", ("XAGUSD",))):
        f[nom] = [(ts(t.entry_time), net_r(t)) for t in tr if t.symbol in syms]
    f["AMDnas"] = [(ts(o["t"]), o["R"]) for o in amd_trades("NAS100")]
    f["AMDoro"] = [(ts(o["t"]), o["R"]) for o in amd_trades("XAUUSD")]
    df, _, _, _ = framework.mercado("BTCUSDT")
    z = df[(df.tipo == "-BSL") & (df.zona == "premium") & (~df.ctrl) & df.mss.notna()]
    f["BSLbtc"] = [(ts(pd.Timestamp(t, tz="UTC")), m - sp / r) for t, m, sp, r in zip(z.t, z.mss, z.sp, z.mss_r)]
    v = vuelta.mercado("XAUUSD")
    v = v[v.dr == 1]
    f["ORIoro"] = [(ts(pd.Timestamp(t, tz="UTC")), r) for t, r in zip(v.t, v.R1)]
    return {k: sorted([(t, r) for t, r in x if INI <= t < FIN]) for k, x in f.items()}


def jugar(ops, w):
    """ops: lista (t, estrategia, R) ordenada. w: riesgo % por estrategia. Devuelve curva por operación y días."""
    b, pk, dd = 1.0, 1.0, 0.0
    dia = {}
    curva = []
    for t, k, r in ops:
        f = w[k] / 100
        if f == 0: continue
        pnl = b * f * r
        b += pnl
        pk = max(pk, b); dd = max(dd, 1 - b / pk)
        d = t.date(); dia[d] = dia.get(d, 0.0) + (f * r if r < 0 else 0.0)
        curva.append((t, b))
    return b, dd, (min(dia.values()) if dia else 0.0), curva


def medir(ops, w, anios, mc=False, seed=7):
    b, dd, peor_dia, curva = jugar(ops, w)
    out = dict(riesgos=w, anual_pct=round(100 * (b ** (1 / anios) - 1), 1), caida_pct=round(100 * dd, 2),
               peor_dia_pct=round(100 * peor_dia, 2), operaciones_anio=round(sum(1 for o in ops if w[o[1]] > 0) / anios, 1))
    m1 = [o for o in ops if o[0] < SPLIT]; m2 = [o for o in ops if o[0] >= SPLIT]
    a1 = (SPLIT - INI).days / 365.25; a2 = (FIN - SPLIT).days / 365.25
    out["mitad1_anual_pct"] = round(100 * (jugar(m1, w)[0] ** (1 / a1) - 1), 1)
    out["mitad2_anual_pct"] = round(100 * (jugar(m2, w)[0] ** (1 / a2) - 1), 1)
    if curva:
        s = pd.Series([c[1] for c in curva], index=pd.DatetimeIndex([c[0] for c in curva]))
        mens = s.resample("ME").last().ffill().pct_change().dropna()
        out["t_meses"] = round(float(mens.mean() / mens.std(ddof=1) * np.sqrt(len(mens))), 2) if len(mens) > 2 and mens.std() > 0 else None
    if mc:
        rng = np.random.default_rng(seed)
        act = [o for o in ops if w[o[1]] > 0]
        rs = np.array([w[o[1]] / 100 * o[2] for o in act])
        dds, fins = [], []
        for _ in range(2000):
            x = rs[rng.integers(len(rs), size=len(rs))]
            eq = np.cumprod(1 + x); p = np.maximum.accumulate(np.r_[1.0, eq])[1:]
            dds.append((1 - eq / p).max()); fins.append(eq[-1])
        out["mc_caida_95_pct"] = round(100 * float(np.percentile(dds, 95)), 2)
        out["mc_anual_mediana_pct"] = round(100 * (float(np.median(fins)) ** (1 / anios) - 1), 1)
        out["mc_anual_peor10_pct"] = round(100 * (float(np.percentile(fins, 10)) ** (1 / anios) - 1), 1)
    return out


def cartera(f, nombres, lim_dd, lim_mc, lim_dia, fijos=None, top=40):
    anios = (FIN - INI).days / 365.25
    ops = sorted([(t, k, r) for k in nombres for t, r in f[k]], key=lambda o: o[0])
    cand = []
    for combo in itertools.product(PASOS, repeat=len(nombres)):
        w = dict(zip(nombres, combo))
        if fijos and any(w[k] != v for k, v in fijos.items()): continue
        if sum(combo) == 0: continue
        b, dd, pd_, _ = jugar(ops, w)
        if dd * 100 >= lim_dd or (lim_dia and -pd_ * 100 >= lim_dia): continue
        cand.append((b, w))
    cand.sort(key=lambda c: -c[0])
    res = []
    for b, w in cand[:top]:
        m = medir(ops, w, anios, mc=True)
        if m["mc_caida_95_pct"] < lim_mc and m["mitad1_anual_pct"] > 0 and m["mitad2_anual_pct"] > 0:
            res.append(m)
        if len(res) >= 5: break
    return res, ops, anios


def main():
    f = flujos()
    resumen = {}
    for k, x in f.items():
        r = np.array([o[1] for o in x])
        resumen[k] = dict(n=len(r), por_anio=round(len(r) / ((FIN - INI).days / 365.25), 1), R=round(float(r.mean()), 3),
                          t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2))
    out = {"estrategias": resumen}
    print(json.dumps(resumen, indent=1))
    # Prop
    nom = ["B24", "AMDnas", "BSLbtc"]
    base_ops = sorted([(t, k, r) for k in nom for t, r in f[k]], key=lambda o: o[0])
    anios = (FIN - INI).days / 365.25
    out["prop_actual (B24 al 0.75 %)"] = medir(base_ops, {"B24": 0.75, "AMDnas": 0, "BSLbtc": 0}, anios, mc=True)
    res, _, _ = cartera(f, nom, 5.0, 6.0, 3.0)
    out["prop_mejores"] = res
    # Real
    nomr = ["B24", "B24oro", "B24plata", "AMDnas", "AMDoro", "BSLbtc", "ORIoro"]
    ops_r = sorted([(t, k, r) for k in nomr for t, r in f[k]], key=lambda o: o[0])
    out["real_actual (B24 al 0.5 %)"] = medir(ops_r, {**{k: 0 for k in nomr}, "B24": 0.5}, anios, mc=True)
    global PASOS
    PASOS = [0.0, 0.25, 0.5, 1.0]
    res, _, _ = cartera(f, nomr, 6.5, 10.0, None, top=400)
    out["real_mejores"] = res
    for k in ("prop_actual (B24 al 0.75 %)", "real_actual (B24 al 0.5 %)"):
        print(k, out[k])
    for k in ("prop_mejores", "real_mejores"):
        print(k)
        for m in out[k]: print("  ", m)
    json.dump(out, open("results/balance.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
