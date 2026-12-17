"""Cuenta real (Ultimate de CC_Mezcla y perfil prudente) con TODA la historia disponible (16 dic 2026). Hipotético.

Estrategias (fibfvg/ultimate_real.todas): Bot 24 h (Prop24 en BTC, S&P, Nasdaq), BSL BTC, CC-AMD Nasdaq, AMD oro, ORI oro.
Historia (fibfvg/largo.py): BTC desde 2018 (Binance), índices y oro desde sep 2022 (IC). Desde $2,500, lotes reales.
Controles por estrategia: R > 0, las dos mitades positivas (regla 2025-08-19 y mitad de la serie), t >= 2.
Cuenta: ganancia al año, peor caída, mitades y Monte Carlo de 36 meses. Variantes: Ultimate tal cual, Ultimate sin BTC en el
Bot 24 h, prudente (1 % + 1.5 %).
    python -m fibfvg.completo_real <carpeta armada por fibfvg.largo> -> results/completo_real.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGLA = pd.Timestamp("2025-08-19", tz="UTC")


def construir():
    """(ops2, base, sin_btc, con_f2f) de la cuenta real (llamar después de largo.ampliar)."""
    from . import ultimate_real as U
    from .engines import net_r
    from .v2_eval import trades
    ops = U.todas()
    # marcar el mercado de cada operación del Bot 24 h
    sym_b24 = {}
    for t in trades((8, 18)):
        sym_b24[(U.ts(t.entry_time), round(net_r(t), 6))] = t.symbol
    ops2 = []
    for o in ops:
        k = o[1]
        if k == "B24": k = "B24 " + sym_b24.get((o[0], round(o[2], 6)), "?")
        ops2.append((o[0], k, o[2], o[3], o[4]))
    base = [(o[0], "B24" if o[1].startswith("B24") else o[1], o[2], o[3], o[4]) for o in ops2]
    sin_btc = [(o[0], "B24" if o[1].startswith("B24") else o[1], o[2], o[3], o[4]) for o in ops2 if o[1] != "B24 BTCUSD"]
    # FVG a FVG (pasa los controles en el fondeo) como pieza opcional de la cuenta real
    from .ciclo import operaciones as f2f
    from .config import SYMBOLS
    from .pips import PIP
    f2 = []
    for sym, ret in (("NAS100", 2), ("US500", 0)):
        for dr in (1, -1):
            for o in f2f(sym, dr, retraso=ret):
                if o["en"] != "FVG-B" or o["obj"] != "LIQ" or o["tarde"]: continue
                f2.append((U.ts(o["t"]), "F2F", o["R"], o["stop_pips"] * PIP[sym] * SYMBOLS[sym].contract * 0.01, 1))
    con_f2f = sorted(sin_btc + f2, key=lambda o: o[0])
    return ops2, base, sin_btc, con_f2f


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar("2018-01-01", "2026-12-05")
    from . import ultimate_real as U
    ops2, base, sin_btc, con_f2f = construir()
    out = dict(nota="hipotético; ver encabezado", estrategias={})
    for k in sorted({o[1] for o in ops2}):
        g = [o for o in ops2 if o[1] == k]; r = np.array([o[2] for o in g]); t0 = pd.DatetimeIndex([o[0] for o in g])
        mid = t0.min() + (t0.max() - t0.min()) / 2
        m = lambda x: round(float(x.mean()), 3) if len(x) else None
        e = dict(n=len(r), desde=str(t0.min().date()), R=round(float(r.mean()), 3),
                 t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2) if len(r) > 2 else None,
                 antes_2025_08_19=m(r[t0 < REGLA]), despues=m(r[t0 >= REGLA]), mitad1=m(r[t0 < mid]), mitad2=m(r[t0 >= mid]))
        e["pasa"] = bool(e["R"] > 0 and e["t"] and e["t"] >= 2 and (e["antes_2025_08_19"] or 0) > 0 and (e["despues"] or 0) > 0
                         and (e["mitad1"] or 0) > 0 and (e["mitad2"] or 0) > 0)
        out["estrategias"][k] = e; print(k, e)
    ult = (dict(B24=4, BSLbtc=4.5, ORIoro=1.0, AMDoro=0.5), True, False)
    variantes = {
        "Ultimate tal cual": (base, ult),
        "Ultimate sin BTC en el Bot 24 h": (sin_btc, ult),
        "Ultimate sin BTC en el Bot 24 h ni BSL": (sin_btc, (dict(B24=4, ORIoro=1.0, AMDoro=0.5), True, False)),
        "Prudente 1 % + 1.5 % (desde $100K)": (base, (dict(B24=1, BSLbtc=1.5), False, False)),
        "Ultimate sin BTC en B24 ni ORI oro": (sin_btc, (dict(B24=4, BSLbtc=4.5, AMDoro=0.5), True, False)),
        "Ultimate sin BTC en B24 + F2F 1 %": (con_f2f, (dict(B24=4, BSLbtc=4.5, ORIoro=1.0, AMDoro=0.5, F2F=1.0), True, False)),
        "Ultimate sin BTC en B24 + F2F 2 %": (con_f2f, (dict(B24=4, BSLbtc=4.5, ORIoro=1.0, AMDoro=0.5, F2F=2.0), True, False)),
        "Prudente sin BTC en B24 + F2F 0.5 %": (con_f2f, (dict(B24=1, BSLbtc=1.5, F2F=0.5), False, False)),
    }
    out["cuenta"] = {}
    for ventana, ini in (("2018-2026", pd.Timestamp("2018-01-01", tz="UTC")), ("nov 2022-2026 (todas las piezas)", pd.Timestamp("2022-11-01", tz="UTC"))):
        U.INI = ini
        for nom, (o, cfg) in variantes.items():
            oo = [x for x in o if x[0] >= ini]
            r = U.medir(oo, cfg)
            out["cuenta"][f"{nom} | {ventana}"] = r
            print(nom, "|", ventana, json.dumps(r, ensure_ascii=False))
    json.dump(out, open(os.path.join(REPO, "results/completo_real.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
