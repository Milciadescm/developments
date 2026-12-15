"""20 años (2006-2026) del bot de fondeo, con lo que la historia larga permite. Hipotético.

Datos: solo hay velas DIARIAS largas (Yahoo: S&P 500 y Nasdaq 100 desde 2005, BTC desde sep 2014, data/long/*.json).
Las velas de 1 hora empiezan en 2024 y las de 15 minutos en 2022, y Dukascopy rechazó la descarga el 15 dic 2026, así que:
  * Setup A de Prop24 (señal diaria, entrada 0.705, stop en el origen, TP 1R, cerrada en 24 h) SÍ se puede probar,
    con una versión diaria: la orden se llena el día que el precio toca la entrada; ese día y el siguiente se revisa
    primero el stop (si la vela toca stop y objetivo, cuenta como pérdida); si no pasa nada, sale al cierre del día
    siguiente (~24 h). Viernes: sale al cierre del viernes.
  * Setup B (4 horas) y FVG a FVG (15 minutos) NO se pueden probar 20 años sin datos intradía.
  * Filtro v2.02: la vela diaria anterior al día de entrada cerró a favor.
Control: la misma versión diaria en 2024-2026 frente al setup A real (con velas de 1 hora) para medir el sesgo.
Cuenta GFT $100K al 0.75 % con el simulador de fibfvg/gft.py (6 % trailing, pago cada 14 días con 5 días rentables).
    python -m fibfvg.veinte_anios -> results/veinte_anios.json
"""
import json

import numpy as np
import pandas as pd

from . import gft
from .config import SYMBOLS
from .longhold import load_long
from .pips import PIP
from .plans import position_engine

MERCADOS = ("US500", "NAS100", "BTCUSD")
MITAD = pd.Timestamp("2016-06-01", tz="UTC")


def operaciones(sym, d, desde="2006-01-01"):
    sp = SYMBOLS[sym].spread
    out = []
    idx = d.index
    for t in position_engine(sym, d, "P2 chandelier", start=desde):
        if t.engine != "position": continue
        leg = getattr(t, "leg", None)
        dr, e = t.direction, t.entry
        if leg is not None:
            ext = leg["hi"] if dr == 1 else leg["lo"]; s = ext - dr * (leg["hi"] - leg["lo"])
        else:
            s = t.stop
        r = (e - s) * dr
        if r <= 3 * sp: continue
        j = int(np.searchsorted(idx, t.entry_time.normalize()))
        if j >= len(idx) - 1 or j < 1: continue
        tp = e + dr * r
        filtro = (d.Close.iloc[j - 1] - d.Open.iloc[j - 1]) * dr > 0
        fin = j if idx[j].dayofweek == 4 else j + 1
        R, k_out = None, fin
        for k in range(j, fin + 1):
            adv = d.Low.iloc[k] if dr == 1 else d.High.iloc[k]
            fav = d.High.iloc[k] if dr == 1 else d.Low.iloc[k]
            if (adv - s) * dr <= 0: R, k_out = -1.0, k; break
            if (fav - tp) * dr >= 0: R, k_out = 1.0, k; break
        if R is None: R = (d.Close.iloc[fin] - e) * dr / r
        R -= sp / r
        out.append(dict(est="P24", sym=sym, t_in=idx[j] + pd.Timedelta(hours=14), t_out=idx[k_out] + pd.Timedelta(hours=20),
                        R=R, pips=R * r / PIP[sym], stop_pips=r / PIP[sym], filtro=bool(filtro)))
    return out


def tabla(g, mitad):
    if len(g) < 5: return dict(n=len(g))
    r = g.R.values
    return dict(n=len(g), por_anio=round(len(g) / max((g.t_in.max() - g.t_in.min()).days / 365.25, 1), 1),
                R=round(float(r.mean()), 3), t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2),
                m1=round(float(g[g.t_in < mitad].R.mean()), 3), m2=round(float(g[g.t_in >= mitad].R.mean()), 3),
                aciertos_pct=round(float((r > 0).mean() * 100)), stop_pips_mediana=round(float(g.stop_pips.median())),
                pips_por_op=round(float(g.pips.mean())), pips_total=round(float(g.pips.sum())))


def cuenta(ops, riesgo=0.0075, cap=0.01, ini=None, fin=None):
    ops = sorted(ops, key=lambda o: o["t_in"]); abiertas, tom = [], []
    for o in ops:
        abiertas = [x for x in abiertas if x["t_out"] > o["t_in"]]
        if (len(abiertas) + 1) * riesgo > cap - 0.0001: continue
        abiertas.append(o); tom.append(o)
    rows = {}
    for o in tom: rows[o["t_out"].normalize()] = rows.get(o["t_out"].normalize(), 0.0) + o["R"] * riesgo * gft.SIZE
    return pd.Series(rows).sort_index(), tom


def main():
    data = {s: load_long(s) for s in MERCADOS}
    todas = []
    for s in MERCADOS: todas += operaciones(s, data[s])
    df = pd.DataFrame(todas).sort_values("t_in").reset_index(drop=True)
    out = dict(nota="hipotético; solo el setup A en versión diaria (ver encabezado)", mitad=str(MITAD.date()), mercados={})
    for nom, g in (("sin filtro", df), ("con vela de ayer (v2.02)", df[df.filtro])):
        out["mercados"][nom] = {s: tabla(g[g.sym == s], MITAD) for s in MERCADOS}
        out["mercados"][nom]["3 mercados"] = tabla(g, MITAD)
        print("\n==", nom)
        for k, v in out["mercados"][nom].items(): print("  ", k, v)
    # control del sesgo de la versión diaria: 2024-2026 diaria vs el setup A real con velas de 1 hora
    from .prop24 import build
    from .engines import net_r
    from . import fractal24
    fractal24.ENTRY_HOURS_NY = (8, 18); a, _ = build(); fractal24.ENTRY_HOURS_NY = None
    real = [net_r(t) for t in a if t.symbol in MERCADOS]
    dd = df[(df.t_in >= pd.Timestamp("2024-03-01", tz="UTC"))]
    out["control_2024_2026"] = dict(A_real_velas_1h=dict(n=len(real), R=round(float(np.mean(real)), 3)),
                                    A_version_diaria=dict(n=len(dd), R=round(float(dd.R.mean()), 3)))
    print("\ncontrol", out["control_2024_2026"])
    # año por año y la cuenta GFT, con el filtro
    g = df[df.filtro]
    out["por_anio"] = {}
    for y, h in g.groupby(g.t_in.dt.year):
        out["por_anio"][int(y)] = dict(ops=len(h), R_total=round(float(h.R.sum()), 1),
                                       pips={s: round(float(h[h.sym == s].pips.sum())) for s in MERCADOS if (h.sym == s).any()})
    ops = [dict(r) for _, r in g.iterrows()]
    d, tom = cuenta(ops)
    out["gft_100k_0.75"] = {}
    for y in range(2006, 2027):
        a0 = pd.Timestamp(f"{y}-01-01", tz="UTC")
        x = gft.account(d, 0.8, 5, None, 0.06, True, start=a0, end=a0 + pd.Timedelta(days=365))
        out["gft_100k_0.75"][y] = dict(pagado=x["paid"], pagos=x["payouts"], quemada=x["breach"])
    eq = d.cumsum(); out["peor_caida_pct"] = round(float((eq.cummax() - eq).max() / 1000), 2)
    print("\npor año (con filtro, cuenta GFT nueva cada 1 ene):")
    for y in out["por_anio"]: print("  ", y, out["por_anio"][y], out["gft_100k_0.75"].get(y))
    print("peor caída", out["peor_caida_pct"])
    json.dump(out, open("results/veinte_anios.json", "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main()
