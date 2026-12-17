"""Bot de fondeo completo en BTC con la historia larga de Binance (BTCUSDT 15 min, ago 2017 -> dic 2026). Hipotético.

En BTC el bot de fondeo es solo Prop24 (setup A diario + setup B de 4 horas; FVG a FVG no opera BTC). Las velas de 1 hora
y diarias (UTC) se arman con las de 15 minutos de Binance (fibfvg/descarga_btc_largo.py). Filtro v2.02 "vela de ayer"
solo en el setup B. Entradas 08-18 NY. Control: en 2024-2026 debe parecerse al resultado con los datos del broker.
    python -m fibfvg.btc_bot_largo <carpeta con data/ armada> -> results/btc_bot_largo.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INICIO = pd.Timestamp("2018-03-01", tz="UTC")       # 6 meses de historia para el sesgo mensual
MITAD = pd.Timestamp("2022-05-01", tz="UTC")


def main(raiz):
    os.chdir(raiz)
    from . import fractal24, gft, intraday24, levels
    from .confluencias import preparar, puntos
    from .engines import net_r
    from .pips import PIP
    levels.START = intraday24.START = INICIO
    from .plans import position_engine
    from .engines import load as cargar_diario

    def setups_largos():                                  # intraday24.setups fija 2024-01-01; aquí desde INICIO
        d = cargar_diario("data/BTCUSD_D1.csv")
        return [t for t in position_engine("BTCUSD", d, "P2 chandelier", start=str(INICIO.date())) if t.engine == "position"]
    intraday24.setups = setups_largos
    import fibfvg.config as cfg
    todos = dict(cfg.SYMBOLS)
    cfg.SYMBOLS.clear(); cfg.SYMBOLS["BTCUSD"] = todos["BTCUSD"]
    from .prop24 import build
    import fibfvg.prop24 as _p; _p.setups = setups_largos
    import fibfvg.prop24 as p24; p24.SYMBOLS = cfg.SYMBOLS; intraday24.SYMBOLS = cfg.SYMBOLS
    fractal24.ENTRY_HOURS_NY = (8, 18); a, b = build(); fractal24.ENTRY_HOURS_NY = None
    D = preparar(levels.load_sym("BTCUSD")[0])
    filas = []
    for setup, L in (("A", a), ("B", b)):
        for t in L:
            if t.symbol != "BTCUSD": continue
            f = puntos(D, t.entry_time, t.direction, t.entry)
            r = abs(t.entry - t.stop); R = net_r(t)
            filas.append(dict(est="P24", setup=setup, sym="BTCUSD", t_in=t.entry_time.tz_convert("UTC"), t_out=t.exit_time.tz_convert("UTC"),
                              R=R, pips=R * r / PIP["BTCUSD"], stop_pips=r / PIP["BTCUSD"], c3=bool(f and f[2] == 1)))
    df = pd.DataFrame(filas).sort_values("t_in")
    df = df[df.t_in >= INICIO]

    def tabla(g):
        if len(g) < 5: return dict(n=len(g))
        r = g.R.values
        return dict(n=len(g), por_anio=round(len(g) / ((g.t_in.max() - g.t_in.min()).days / 365.25), 1), R=round(float(r.mean()), 3),
                    t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2), m1=round(float(g[g.t_in < MITAD].R.mean()), 3),
                    m2=round(float(g[g.t_in >= MITAD].R.mean()), 3), aciertos_pct=round(float((r > 0).mean() * 100)),
                    stop_pips_mediana=round(float(g.stop_pips.median())), pips_por_op=round(float(g.pips.mean())),
                    pips_total=round(float(g.pips.sum())))
    v202 = df[(df.setup == "A") | df.c3]
    out = dict(nota="hipotético; BTCUSDT Binance; mitad = 2022-05-01", desde=str(INICIO.date()),
               setup_A=tabla(df[df.setup == "A"]), setup_B_sin_filtro=tabla(df[df.setup == "B"]),
               setup_B_vela_a_favor=tabla(df[(df.setup == "B") & df.c3]), setup_B_vela_en_contra=tabla(df[(df.setup == "B") & ~df.c3]),
               bot_v201=tabla(df), bot_v202=tabla(v202),
               control_desde_2024_11_24=tabla(df[df.t_in >= pd.Timestamp("2024-11-24", tz="UTC")]),
               control_v202_desde_2024_11_24=tabla(v202[v202.t_in >= pd.Timestamp("2024-11-24", tz="UTC")]))
    for k, v in out.items(): print(k, v)
    # año por año y una cuenta GFT $100K al 0.75 % que empieza cada 1 de enero
    from .gft_combo import dias
    ops = [dict(r) for _, r in v202.iterrows()]
    d, tom, _ = dias(ops, {"P24": 0.0075})
    out["por_anio"] = {}
    for y in range(INICIO.year, 2027):
        h = v202[v202.t_in.dt.year == y]
        a0 = pd.Timestamp(f"{y}-01-01", tz="UTC")
        x = gft.account(d, 0.8, 5, None, 0.06, True, start=a0, end=a0 + pd.Timedelta(days=365))
        out["por_anio"][y] = dict(ops=len(h), R_total=round(float(h.R.sum()), 2), pips=round(float(h.pips.sum())),
                                  gft_pagado=x["paid"], gft_pagos=x["payouts"], gft_quemada=x["breach"])
        print(y, out["por_anio"][y])
    eq = d.cumsum(); out["peor_caida_pct_0.75"] = round(float((eq.cummax() - eq).max() / 1000), 2)
    print("peor caída", out["peor_caida_pct_0.75"])
    json.dump(out, open(os.path.join(REPO, "results/btc_bot_largo.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
