"""Backtest completo con TODA la historia disponible (16 dic 2026): bot de fondeo (Prop24 V2.02 + FVG a FVG) y los 4 controles.
Hipotético.

Historia (fibfvg/largo.py): BTC desde 2018 (Binance), S&P 500 y Nasdaq 100 desde sep 2022 (velas de 15 min del broker IC; antes no
hay datos intradía). Mitades: la regla de siempre (2025-08-19) y, además, la mitad de cada serie.
Presets comparados (cuenta GFT $100K, Prop24 0.75 % + FVG a FVG 0.2 %, 1 % flotante):
  P1 actual      : Prop24 BTC + S&P + Nasdaq (sin filtro) + F2F Nasdaq y S&P
  P2 sin BTC     : Prop24 S&P + Nasdaq + F2F
  P3 sin BTC + vela de ayer en el setup B
  P4 solo F2F (más riesgo: 0.4 %)
Controles: 1) R por operación > +0.46 (mejor actual); 2) las dos mitades positivas; 3) t >= 2; 4) peor caída < 5 % en $100K.
    python -m fibfvg.completo <carpeta armada por fibfvg.largo> -> results/completo.json (+ meses del ganador para proyectar)
"""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGLA = pd.Timestamp("2025-08-19", tz="UTC")
INI_GFT = pd.Timestamp("2022-11-01", tz="UTC")
FIN = pd.Timestamp("2026-12-05", tz="UTC")
MEJOR_R = 0.46


def stats(g):
    if len(g) < 5: return dict(n=len(g))
    r = g.R.values; t0 = g.t_in
    mid = t0.min() + (t0.max() - t0.min()) / 2
    m = lambda x: round(float(x.mean()), 3) if len(x) else None
    return dict(n=len(g), desde=str(t0.min().date()), por_anio=round(len(g) / max((t0.max() - t0.min()).days / 365.25, 0.5), 1),
                R=round(float(r.mean()), 3), t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2),
                antes_2025_08_19=m(g[t0 < REGLA].R), despues=m(g[t0 >= REGLA].R),
                mitad1=m(g[t0 < mid].R), mitad2=m(g[t0 >= mid].R), aciertos_pct=round(float((r > 0).mean() * 100)),
                stop_pips=round(float(g.stop_pips.median())), pips_por_op=round(float(g.pips.mean())))


def construir():
    """Operaciones de todas las piezas (llamar después de largo.ampliar)."""
    from . import fractal24, gft
    from .ciclo import operaciones as f2f
    from .confluencias import preparar, puntos
    from .engines import net_r
    from .gft_combo import dias
    from .levels import load_sym
    from .pips import PIP
    from .prop24 import build
    fractal24.ENTRY_HOURS_NY = (8, 18); a, b = build(); fractal24.ENTRY_HOURS_NY = None
    D = {s: preparar(load_sym(s)[0]) for s in ("BTCUSD", "US500", "NAS100")}
    filas = []
    ida = {id(t) for t in a}
    for t in a + b:
        if t.symbol not in D: continue
        f = puntos(D[t.symbol], t.entry_time, t.direction, t.entry)
        r = abs(t.entry - t.stop); R = net_r(t)
        filas.append(dict(est="P24", setup="A" if id(t) in ida else "B", sym=t.symbol, t_in=t.entry_time.tz_convert("UTC"),
                          t_out=t.exit_time.tz_convert("UTC"), R=R, pips=R * r / PIP[t.symbol], stop_pips=r / PIP[t.symbol],
                          c3=bool(f and f[2] == 1)))
    for sym, ret in (("NAS100", 2), ("US500", 0)):
        for dr in (1, -1):
            for o in f2f(sym, dr, retraso=ret):
                if o["en"] != "FVG-B" or o["obj"] != "LIQ" or o["tarde"]: continue
                filas.append(dict(est="F2F", setup="F2F", sym=sym, t_in=o["t"].tz_convert("UTC"), t_out=o["salida"].tz_convert("UTC"),
                                  R=o["R"], pips=o["pips"], stop_pips=o["stop_pips"], c3=True))
    df = pd.DataFrame(filas).sort_values("t_in").reset_index(drop=True)
    df = df[df.t_in < FIN]
    return df


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar("2018-01-01", str(FIN.date()))
    df = construir()
    from . import gft
    from .gft_combo import dias
    out = dict(nota="hipotético; ver encabezado", piezas={})
    for (est, setup, sym), g in df.groupby(["est", "setup", "sym"]):
        out["piezas"][f"{est} {setup} {sym}"] = stats(g)
    for setup in ("B",):
        for sym in ("BTCUSD", "US500", "NAS100"):
            g = df[(df.setup == setup) & (df.sym == sym)]
            out["piezas"][f"P24 B {sym} vela a favor"] = stats(g[g.c3]); out["piezas"][f"P24 B {sym} vela en contra"] = stats(g[~g.c3])
    for k, v in out["piezas"].items(): print(k, v)
    presets = {
        "P1 actual (3 mercados + F2F)": (df, {"P24": 0.0075, "F2F": 0.002}),
        "P2 sin BTC": (df[df.sym != "BTCUSD"], {"P24": 0.0075, "F2F": 0.002}),
        "P3 sin BTC + vela de ayer en B": (df[(df.sym != "BTCUSD") & ((df.setup != "B") | df.c3)], {"P24": 0.0075, "F2F": 0.002}),
        "P4 solo F2F 0.4 %": (df[df.est == "F2F"], {"F2F": 0.004}),
        "P5 sin BTC, F2F 0.3 %": (df[df.sym != "BTCUSD"], {"P24": 0.0075, "F2F": 0.003}),
    }
    out["presets"] = {}
    starts = pd.date_range(INI_GFT, FIN - pd.Timedelta(days=365), freq="MS")
    meses_tot = (FIN - INI_GFT).days / 30.44
    semanas = (FIN - INI_GFT).days / 7
    for nom, (h, rk) in presets.items():
        h = h[h.t_in >= INI_GFT]
        ops = [dict(r) for _, r in h.iterrows()]
        d, tom, salt = dias(ops, rk)
        T = pd.DataFrame(tom)
        full = gft.account(d, 0.8, 5, None, 0.06, True, start=INI_GFT, end=FIN)
        w = [gft.account(d, 0.8, 5, None, 0.06, True, start=s, end=s + pd.Timedelta(days=365)) for s in starts]
        eq = d.cumsum(); dd = float((eq.cummax() - eq).max() / 1000)
        st = stats(T)
        c = dict(R_mayor_046=bool(st["R"] > MEJOR_R), mitades_regla=bool(st["antes_2025_08_19"] > 0 and st["despues"] > 0),
                 mitades_serie=bool(st["mitad1"] > 0 and st["mitad2"] > 0), t_2=bool(st["t"] >= 2), caida_5=bool(dd < 5))
        mensual = d.groupby(d.index.tz_localize(None).to_period("M")).sum() if len(d) else pd.Series(dtype=float)
        out["presets"][nom] = dict(
            operaciones=st, controles=c, pasa_los_4=bool(c["R_mayor_046"] and c["mitades_regla"] and c["t_2"] and c["caida_5"]),
            gft=dict(por_mes=round(full["paid"] / meses_tot), pagos=full["payouts"], quemada=full["breach"],
                     mediana_12m=int(np.median([x["paid"] for x in w])), peor_12m=min(x["paid"] for x in w),
                     mejor_12m=max(x["paid"] for x in w), quemadas_12m=f"{sum(bool(x['breach']) for x in w)} de {len(w)}",
                     peor_caida_pct=round(dd, 2), meses_negativos=f"{int((mensual < 0).sum())} de {len(mensual)}"),
            pips_semana={s: round(float(T[T.sym == s].pips.sum()) / semanas) for s in ("BTCUSD", "US500", "NAS100") if len(T) and (T.sym == s).any()},
            por_anio={int(y): dict(ops=len(g), R=round(float(g.R.sum()), 1)) for y, g in T.groupby(T.t_in.dt.year)})
        print("\n==", nom, json.dumps(out["presets"][nom], ensure_ascii=False))
        # meses (fracción de la cuenta por día hábil) para proyectar
        cal = pd.bdate_range(INI_GFT.tz_localize(None), FIN.tz_localize(None) - pd.Timedelta(days=1))
        dd_ = d.copy(); dd_.index = dd_.index.tz_localize(None)
        s = dd_.groupby(dd_.index).sum().reindex(cal, fill_value=0.0) / gft.SIZE
        pickle.dump([g.values for _, g in s.groupby(s.index.to_period("M"))],
                    open(os.path.join(REPO, "data/largo", f"meses_{nom.split()[0]}.pkl"), "wb"))
    json.dump(out, open(os.path.join(REPO, "results/completo.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
