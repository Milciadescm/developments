"""Killzones (indicador KZP [TFO] del usuario) — qué hace el precio en cada una, y el barrido de Asia en Londres (11 dic 2026).

Horas NY del indicador: ASIA 20:00-00:00, LNDN 02:00-05:00, NYAM 09:30-11:00, NYPM 13:30-16:00.
1) Tasa de toque: cuántas veces el alto / bajo de cada killzone es tocado después, antes del cierre de las 17:00 NY del día
   siguiente (el KZP mide algo parecido en su tabla).
2) Juego "Judas de Londres": en LNDN el precio barre el alto (o bajo) de ASIA y una vela M15 cierra otra vez dentro del rango de Asia
   -> venta (compra). Stop = extremo del barrido + spread + 0.1 ATR. Objetivo 2R o el lado opuesto de Asia. Cierre a las 16:00 NY
   (cabe en las reglas de 24 h de GFT). Filtro opcional: sesgo diario (cierre de ayer contra la media de 20 días).
    python -m fibfvg.killzones [XAUUSD] -> results/killzones_<SYM>.json
"""
import json
import sys

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .pips import PIP

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz=NY)
KZ = {"ASIA": (20 * 60, 24 * 60), "LNDN": (120, 300), "NYAM": (570, 660), "NYPM": (810, 960)}


def load(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    d["m"] = d.index.hour * 60 + d.index.minute
    d["dia"] = d.index.date
    return d


def main(sym="XAUUSD"):
    d = load(sym)
    day = d.groupby("dia").agg(H=("High", "max"), L=("Low", "min"), C=("Close", "last"))
    tr = pd.concat([day.H - day.L, (day.H - day.C.shift()).abs(), (day.L - day.C.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().shift()
    sesgo = np.sign(day.C.shift() - day.C.rolling(20).mean().shift())
    dias = list(day.index)
    sp = SYMBOLS[sym].spread
    toque = {k: {"alto": [], "bajo": []} for k in KZ}
    ops = []
    for n, dia in enumerate(dias[21:-2], start=21):
        prev = dias[n - 1]
        # Asia = 20:00-24:00 NY de la tarde anterior
        asia = d[(d.dia == prev) & (d.m >= KZ["ASIA"][0])]
        hoy = d[d.dia == dia]
        sig = d[(d.dia == dias[n + 1]) & (d.m < 17 * 60)]
        if len(asia) < 8 or len(hoy) < 40: continue
        for k, (a, b) in KZ.items():
            z = asia if k == "ASIA" else hoy[(hoy.m >= a) & (hoy.m < b)]
            if len(z) < 4: continue
            fin_z = z.index[-1]
            despues = pd.concat([hoy[hoy.index > fin_z], sig])
            if not len(despues): continue
            toque[k]["alto"].append(bool(despues.High.max() > z.High.max()))
            toque[k]["bajo"].append(bool(despues.Low.min() < z.Low.min()))
        ah, al = asia.High.max(), asia.Low.min()
        ln = hoy[(hoy.m >= 120) & (hoy.m < 300)]
        resto = hoy[(hoy.m >= 300) & (hoy.m < 16 * 60)]
        a_ = atr.get(dia, np.nan)
        if not np.isfinite(a_): continue
        ext_h, ext_l, dr = -1e18, 1e18, 0
        for k, (ts, b) in enumerate(ln.iterrows()):
            ext_h, ext_l = max(ext_h, b.High), min(ext_l, b.Low)
            if dr == 0 and b.High > ah: dr = -1
            if dr == 0 and b.Low < al: dr = 1
            if dr == -1 and b.Close < ah: e, stop = b.Close, ext_h + sp + 0.1 * a_
            elif dr == 1 and b.Close > al: e, stop = b.Close, ext_l - sp - 0.1 * a_
            else: continue
            risk = abs(e - stop)
            if risk <= 2 * sp: break
            camino = pd.concat([ln.iloc[k + 1:], resto])
            fila = dict(t=str(ts)[:16], lado="venta" if dr == -1 else "compra", sesgo=bool(sesgo.get(dia, 0) == dr),
                        mitad=1 if ts < SPLIT else 2, stop_pips=round(risk / PIP[sym], 1))
            for nom, tp in (("2R", e + dr * 2 * risk), ("asia_opuesto", al if dr == -1 else ah)):
                if dr * (tp - e) <= 0: fila[f"R_{nom}"] = None; continue
                px = None
                for _, x in camino.iterrows():
                    if (x.High >= stop) if dr == -1 else (x.Low <= stop): px = stop; break
                    if (x.Low <= tp) if dr == -1 else (x.High >= tp): px = tp; break
                if px is None: px = camino.Close.iloc[-1] if len(camino) else e
                fila[f"R_{nom}"] = round((dr * (px - e) - sp) / risk, 3)
                fila[f"pips_{nom}"] = round(dr * (px - e) / PIP[sym], 1)
            ops.append(fila)
            break
    def st(z, col):
        z = [x for x in z if x.get(f"R_{col}") is not None]
        if len(z) < 5: return dict(n=len(z))
        r = np.array([x[f"R_{col}"] for x in z]); h = np.array([x["mitad"] for x in z])
        eq, pk, dd = 1.0, 1.0, 0.0
        for v in r: eq *= 1 + 0.0075 * v; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
        return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                    gana=round(float((r > 0).mean()), 2), mitad1=round(float(r[h == 1].mean()), 3), mitad2=round(float(r[h == 2].mean()), 3),
                    caida_pct=round(100 * dd, 1), pips_media=round(float(np.mean([x[f"pips_{col}"] for x in z])), 1))
    res = dict(simbolo=sym, datos=f"{d.index[0].date()} a {d.index[-1].date()}",
               toque_pct={k: {s: round(100 * np.mean(v), 1) for s, v in t.items() if v} for k, t in toque.items()},
               judas_londres={col: dict(todas=st(ops, col), con_sesgo=st([x for x in ops if x["sesgo"]], col),
                                        contra_sesgo=st([x for x in ops if not x["sesgo"]], col)) for col in ("2R", "asia_opuesto")})
    json.dump(res, open(f"results/killzones_{sym}.json", "w"), indent=1, ensure_ascii=False)
    return res


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else "XAUUSD")
    print(r["simbolo"], r["datos"]); print("toque", r["toque_pct"])
    for col, v in r["judas_londres"].items():
        for k, s in v.items(): print(col, k, s)
