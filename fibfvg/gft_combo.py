"""Simulador de GFT: bot de fondeo (Prop24 V2, setups A diario + B 4 h, 08-18 NY) junto con el EA de FVG a FVG v1.10
(NAS100 con retraso 2 y US500 al cierre del MSS; barrido KZP, objetivo liquidez). 15 dic 2026. Hipotético.

Reglas GFT Instant Premium $100K (fibfvg/gft.py): 6 % trailing, 1 % flotante (riesgo abierto de todas las operaciones), pago cada
14 días con 5 días rentables (>= 0.5 %), 80 % para el trader. Mercados de fondeo: BTC, US500, NAS100 (CLAUDE.md).
Cada operación arriesga un % fijo de $100K según su estrategia; si el riesgo abierto + el nuevo pasa del 1 %, la operación se salta.
También mide los pips por semana de cada mercado (regla del 15 dic: 1R = 100 pips; meta del fundador: 500 pips por semana).
    python -m fibfvg.gft_combo -> results/gft_combo.json
"""
import json

import numpy as np
import pandas as pd

from . import fractal24, gft
from .ciclo import operaciones as f2f_ops
from .config import SYMBOLS
from .engines import net_r
from .pips import PIP
from .prop24 import build

PROP = ("BTCUSD", "US500", "NAS100")
SIZE = 100_000.0


def lista():
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build()
    fractal24.ENTRY_HOURS_NY = None
    ops = []
    for t, setup in [(x, "P24 diario") for x in a] + [(x, "P24 4h") for x in b]:
        if t.symbol not in PROP: continue
        R = net_r(t); r = abs(t.entry - t.stop)
        ops.append(dict(est="P24", setup=setup, sym=t.symbol, t_in=t.entry_time.tz_convert("UTC"), t_out=t.exit_time.tz_convert("UTC"),
                        R=R, stop_pips=r / PIP[t.symbol], pips=R * r / PIP[t.symbol]))
    for sym, ret in (("NAS100", 2), ("US500", 0)):
        for dr in (1, -1):
            for o in f2f_ops(sym, dr, retraso=ret):
                if o["en"] != "FVG-B" or o["obj"] != "LIQ" or o["tarde"]: continue
                ops.append(dict(est="F2F", setup="F2F", sym=sym, t_in=o["t"].tz_convert("UTC"), t_out=o["salida"].tz_convert("UTC"),
                                R=o["R"], stop_pips=o["stop_pips"], pips=o["pips"]))
    ops = [o for o in ops if o["t_in"] >= gft.START and o["t_in"] < gft.NOW]
    return sorted(ops, key=lambda o: o["t_in"])


def dias(ops, riesgo, cap=0.01):
    abiertas, tomadas, salt = [], [], 0
    for o in ops:
        rk = riesgo.get(o["est"], 0)
        if rk <= 0: continue
        abiertas = [x for x in abiertas if x["t_out"] > o["t_in"]]
        if sum(x["rk"] for x in abiertas) + rk > cap - 0.0001:
            salt += 1; continue
        x = dict(o, rk=rk); abiertas.append(x); tomadas.append(x)
    rows = {}
    for o in tomadas:
        d = o["t_out"].normalize(); rows[d] = rows.get(d, 0.0) + o["R"] * o["rk"] * SIZE
    return pd.Series(rows).sort_index(), tomadas, salt


def main():
    ops = lista()
    out = dict(nota="hipotético; GFT Instant Premium $100K; 1 % flotante; 6 % trailing; pago cada 14 días con 5 días rentables; 80 %")
    semanas = (gft.NOW - gft.START).days / 7
    # pips por semana, por estrategia y mercado (nunca se suman mercados)
    out["pips_por_semana"] = {}
    print("== pips por semana (todas las señales, sin el filtro del 1 %)")
    for est in ("P24", "F2F"):
        for sym in PROP:
            g = [o for o in ops if o["est"] == est and o["sym"] == sym]
            if not g: continue
            f = dict(operaciones=len(g), por_semana=round(len(g) / semanas, 2), stop_pips=round(float(np.median([o["stop_pips"] for o in g]))),
                     pips_por_op=round(float(np.mean([o["pips"] for o in g])), 1), pips_por_semana=round(sum(o["pips"] for o in g) / semanas),
                     R_real=round(float(np.mean([o["R"] for o in g])), 3))
            out["pips_por_semana"][f"{est} {sym}"] = f; print(" ", est, sym, f)
    escenarios = {
        "Prop24 solo 0.9 % (actual)": {"P24": 0.009},
        "F2F solo 0.45 %": {"F2F": 0.0045},
        "Prop24 0.45 % + F2F 0.45 %": {"P24": 0.0045, "F2F": 0.0045},
        "Prop24 0.6 % + F2F 0.3 %": {"P24": 0.006, "F2F": 0.003},
        "Prop24 0.5 % + F2F 0.25 %": {"P24": 0.005, "F2F": 0.0025},
        "Prop24 0.75 % + F2F 0.2 %": {"P24": 0.0075, "F2F": 0.002},
    }
    out["gft"] = {}
    print("\n== GFT $100K", gft.START.date(), "a", gft.NOW.date())
    st = pd.date_range("2024-08-01", "2025-11-01", freq="MS", tz="UTC")
    for nom, rk in escenarios.items():
        d, tomadas, salt = dias(ops, rk)
        full = gft.account(d, 0.8, 5, None, 0.06, True)
        w = [gft.account(d, 0.8, 5, None, 0.06, True, start=s, end=s + pd.Timedelta(days=365)) for s in st]
        eq = d.cumsum(); dd = float((eq.cummax() - eq).max() / 1000)
        meses = (gft.NOW - gft.START).days / 30.44
        f = dict(operaciones=len(tomadas), saltadas_1pct=salt, por_semana=round(len(tomadas) / semanas, 2),
                 cobrado_total=full["paid"], por_mes=round(full["paid"] / meses), pagos=full["payouts"], quemada=full["breach"],
                 mediana_12m=int(np.median([x["paid"] for x in w])), peor_12m=min(x["paid"] for x in w), quemadas_12m=sum(bool(x["breach"]) for x in w),
                 peor_caida_pct=round(dd, 2), dias_rentables=int((d >= 500).sum()),
                 R100_por_semana=round(sum(o["pips"] for o in tomadas) / 100 / semanas, 2))
        out["gft"][nom] = f; print(" ", nom, f)
    json.dump(out, open("results/gft_combo.json", "w"), indent=1, default=str, ensure_ascii=False)


if __name__ == "__main__":
    main()
