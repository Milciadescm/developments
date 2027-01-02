"""Marcador de confluencias (15 dic 2026): ¿las señales con más confluencias ganan más pips? Hipotético.

Operaciones: Prop24 V2 (diario + 4 h, 08-18 NY; BTC, US500, NAS100) y FVG a FVG v1.10 (NAS100 retraso 2, US500 y oro al cierre del MSS).
Un punto por cada confluencia a favor de la dirección de la operación, medida solo con datos anteriores a la entrada:
  C1 sesgo   : sesgo semanal y mensual (fibfvg/engines.htf_bias) en la dirección de la operación
  C2 killzone: la entrada ocurre en ASIA 20-24, LNDN 02-05, NYAM 09:30-11 o NYPM 13:30-16 NY
  C3 día     : la vela del día anterior cerró en la dirección de la operación
  C4 zona    : venta en premium / compra en discount de la semana anterior (sobre / bajo su punto medio)
  C5 lunes   : de martes a viernes, el extremo del lunes contrario a la operación sigue sin romperse (venta: nadie superó el alto
               del lunes; compra: nadie rompió el bajo del lunes). Es la observación del fundador del 15 dic, generalizada.
Método (regla de siempre): cada confluencia y el corte del puntaje se eligen con la primera mitad (antes del 2025-08-19) y se
juzgan con la segunda. Pips por mercado (nunca se suman entre mercados) y R real.
    python -m fibfvg.confluencias -> results/confluencias.json
"""
import json

import numpy as np
import pandas as pd

from . import fractal24, gft
from .ciclo import operaciones as f2f_ops
from .engines import htf_bias, net_r
from .gft_combo import dias
from .levels import load_sym
from .pips import PIP
from .prop24 import build

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz="UTC")
KZ = [(1200, 1440), (120, 300), (570, 660), (810, 960)]
C = ["C1 sesgo", "C2 killzone", "C3 día", "C4 zona", "C5 lunes"]


def diario_ic(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    g = d.groupby((d.index + pd.Timedelta(hours=7)).normalize().tz_localize(None))
    return g.agg(Open=("Open", "first"), High=("High", "max"), Low=("Low", "min"), Close=("Close", "last"))


def preparar(daily):
    D = daily.copy()
    D.index = pd.DatetimeIndex(D.index).tz_localize(None).normalize()
    D = D[~D.index.duplicated()]
    hb = htf_bias(D)
    wk = D.resample("W-FRI").agg(dict(High="max", Low="min")).dropna()
    mid = ((wk.High + wk.Low) / 2)
    mid.index = mid.index + pd.Timedelta(days=1)                       # la semana anterior se conoce desde el sábado
    D["mid_sem_ant"] = mid.reindex(D.index.union(mid.index)).ffill().reindex(D.index)
    D["w"], D["m"] = hb.w, hb.m
    D["dir_ayer"] = np.sign(D.Close - D.Open).shift(1)
    return D


def puntos(D, t, d, px):
    ny = t.tz_convert(NY)
    dia = (ny + pd.Timedelta(hours=7)).normalize().tz_localize(None)
    i = D.index.searchsorted(dia)
    if i <= 0 or i >= len(D) + 1: return None
    i = min(i, len(D) - 1)
    if D.index[i] != dia: i = i - 1 if D.index[i] > dia else i
    row = D.iloc[i]
    mm = ny.hour * 60 + ny.minute
    c1 = int(row.w == d and row.m == d)
    c2 = int(any(a <= mm < b for a, b in KZ))
    c3 = int(row.dir_ayer == d)
    c4 = int(not np.isnan(row.mid_sem_ant) and (px > row.mid_sem_ant if d == -1 else px < row.mid_sem_ant))
    c5 = 0
    wd = dia.dayofweek
    if 1 <= wd <= 4:
        lunes = dia - pd.Timedelta(days=wd)
        sem = D[(D.index >= lunes) & (D.index < dia)]
        if len(sem) and sem.index[0] == lunes:
            if d == -1: c5 = int(np.max(sem.High.values[1:], initial=-np.inf) <= sem.High.iloc[0] and px < sem.High.iloc[0])
            else: c5 = int(np.min(sem.Low.values[1:], initial=np.inf) >= sem.Low.iloc[0] and px > sem.Low.iloc[0])
    return [c1, c2, c3, c4, c5]


def lista():
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build()
    fractal24.ENTRY_HOURS_NY = None
    ops = []
    Dp = {s: preparar(load_sym(s)[0]) for s in ("BTCUSD", "US500", "NAS100")}
    ida = {id(t) for t in a}
    for t in a + b:
        if t.symbol not in Dp: continue
        R = net_r(t); r = abs(t.entry - t.stop)
        f = puntos(Dp[t.symbol], t.entry_time, t.direction, t.entry)
        if f is None: continue
        ops.append(dict(est="P24", setup="A" if id(t) in ida else "B", sym=t.symbol, t_in=t.entry_time.tz_convert("UTC"), t_out=t.exit_time.tz_convert("UTC"), R=R,
                        pips=R * r / PIP[t.symbol], stop_pips=r / PIP[t.symbol], **dict(zip(C, f))))
    for sym, ret in (("NAS100", 2), ("US500", 0), ("XAUUSD", 0)):
        D = preparar(diario_ic(sym))
        for dr in (1, -1):
            for o in f2f_ops(sym, dr, retraso=ret):
                if o["en"] != "FVG-B" or o["obj"] != "LIQ" or o["tarde"]: continue
                f = puntos(D, o["t"], dr, o["e"] * dr)
                if f is None: continue
                ops.append(dict(est="F2F", setup="F2F", sym=sym, t_in=o["t"].tz_convert("UTC"), t_out=o["salida"].tz_convert("UTC"), R=o["R"],
                                pips=o["pips"], stop_pips=o["stop_pips"], **dict(zip(C, f))))
    df = pd.DataFrame(ops).sort_values("t_in").reset_index(drop=True)
    df["puntaje"] = df[C].sum(axis=1)
    df["mitad"] = np.where(df.t_in < SPLIT, 1, 2)
    return df


def tabla(g):
    if len(g) < 8: return dict(n=len(g))
    r = g.R.values
    return dict(n=len(g), R=round(float(r.mean()), 3), t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2),
                m1=round(float(g[g.mitad == 1].R.mean()), 3) if (g.mitad == 1).sum() else None,
                m2=round(float(g[g.mitad == 2].R.mean()), 3) if (g.mitad == 2).sum() else None,
                aciertos_pct=round(float((r > 0).mean() * 100)),
                pips_por_op={s: round(float(g[g.sym == s].pips.mean())) for s in sorted(g.sym.unique())})


def main():
    df = lista()
    out = dict(nota="hipotético; confluencias medidas antes de la entrada; elegir con mitad 1, juzgar con mitad 2")
    for est in ("P24", "F2F"):
        g = df[df.est == est]
        out[est] = dict(base=tabla(g), confluencias={}, puntaje={})
        print(f"\n== {est}  base {out[est]['base']}")
        for c in C:
            con, sin = g[g[c] == 1], g[g[c] == 0]
            fila = dict(con=tabla(con), sin=tabla(sin), dif_m1=None, dif_m2=None)
            if len(con) and len(sin):
                fila["dif_m1"] = round(float(con[con.mitad == 1].R.mean() - sin[sin.mitad == 1].R.mean()), 3)
                fila["dif_m2"] = round(float(con[con.mitad == 2].R.mean() - sin[sin.mitad == 2].R.mean()), 3)
            out[est]["confluencias"][c] = fila
            print(f"  {c:12s} con n {len(con):4d} R {fila['con'].get('R')} | sin n {len(sin):4d} R {fila['sin'].get('R')} | diferencia m1 {fila['dif_m1']} m2 {fila['dif_m2']}")
        for p in range(0, 6):
            out[est]["puntaje"][str(p)] = tabla(g[g.puntaje == p])
            v = out[est]["puntaje"][str(p)]
            if v.get("n", 0) >= 8: print(f"  puntaje {p}: n {v['n']:4d} R {v['R']:+.3f} t {v['t']:+.2f} m1 {v['m1']} m2 {v['m2']} ac {v['aciertos_pct']}% pips {v['pips_por_op']}")
        # confluencias que ayudan en la mitad 1 (elegidas sin mirar la mitad 2)
        buenas = [c for c in C if (out[est]["confluencias"][c]["dif_m1"] or 0) > 0]
        g2 = g.assign(pts=g[buenas].sum(axis=1)) if buenas else g.assign(pts=0)
        mejor, corte = None, 0
        for k in range(0, len(buenas) + 1):
            h1 = g2[(g2.mitad == 1) & (g2.pts >= k)]
            if len(h1) < max(10, 0.3 * (g2.mitad == 1).sum()): continue
            if mejor is None or h1.R.mean() > mejor: mejor, corte = h1.R.mean(), k
        sel = g2[g2.pts >= corte]
        out[est]["elegido"] = dict(confluencias=buenas, corte=corte, filtrado=tabla(sel), descartado=tabla(g2[g2.pts < corte]))
        print(f"  ELEGIDO con mitad 1: {buenas}, puntaje >= {corte}: {out[est]['elegido']['filtrado']}")
        print(f"     descartadas: {out[est]['elegido']['descartado']}")
        df.loc[g.index, "pasa"] = (g2.pts >= corte).values
    # GFT con y sin el filtro (Prop24 0.75 % + F2F 0.2 %, solo mercados de fondeo)
    out["gft"] = {}
    st = pd.date_range("2024-08-01", "2025-11-01", freq="MS", tz="UTC")
    for nom, h in (("sin filtro", df), ("con filtro", df[df.pasa.astype(bool)])):
        ops = [dict(r) for _, r in h[h.sym.isin(["BTCUSD", "US500", "NAS100"])].iterrows()]
        ops = [o for o in ops if gft.START <= o["t_in"] < gft.NOW]
        d, tomadas, salt = dias(ops, {"P24": 0.0075, "F2F": 0.002})
        full = gft.account(d, 0.8, 5, None, 0.06, True)
        w = [gft.account(d, 0.8, 5, None, 0.06, True, start=s, end=s + pd.Timedelta(days=365)) for s in st]
        eq = d.cumsum(); dd = float((eq.cummax() - eq).max() / 1000)
        meses = (gft.NOW - gft.START).days / 30.44; semanas = (gft.NOW - gft.START).days / 7
        f = dict(operaciones=len(tomadas), por_mes=round(full["paid"] / meses), mediana_12m=int(np.median([x["paid"] for x in w])),
                 peor_12m=min(x["paid"] for x in w), quemadas_12m=sum(bool(x["breach"]) for x in w), peor_caida_pct=round(dd, 2),
                 pips_semana={s: round(sum(o["pips"] for o in tomadas if o["sym"] == s) / semanas) for s in ("BTCUSD", "US500", "NAS100")})
        out["gft"][nom] = f; print("\nGFT", nom, f)
    json.dump(out, open("results/confluencias.json", "w"), indent=1, default=str, ensure_ascii=False)


if __name__ == "__main__":
    main()
