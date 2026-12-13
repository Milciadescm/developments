"""Cuartos semanales: ¿el jueves (Q4) completa la semana en índices? (13 dic 2026). Hipotético.

Semana de trading: lunes = domingo 18:00 a lunes 18:00 NY, ..., viernes. True open semanal = apertura del martes (lunes 18:00, Q2).
Dirección de la semana al abrir el día D = precio de apertura de D vs true open (arriba = alcista).
Preguntas para D = miércoles, jueves y viernes (los dos últimos sirven de comparación):
  1. ¿D pasa el extremo de la semana hasta ahora en la dirección de la semana? ¿Y el contrario?
  2. Operación (cabe en 24 h): entrar a la apertura de D a favor de la dirección de la semana; stop al otro lado del día anterior
     (bajo de ayer en compras) + colchón; objetivos 2R o "extremo de la semana"; cierre al final de D (18:00 NY).
  Filtro opcional: dirección semanal igual al sesgo de la semana anterior (cierre de la semana anterior vs su apertura).
    python -m fibfvg.jueves -> results/jueves.json
"""
import json

import numpy as np
import pandas as pd

from .smt import load, spread

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19")
MERCADOS = ["NAS100", "US500", "XAUUSD", "BTCUSDT"]
NOMBRE = {2: "miercoles", 3: "jueves", 4: "viernes"}


def dias(d):
    t = d.index.tz_localize(None)
    td = (t + pd.Timedelta(hours=6)).normalize()
    x = pd.DataFrame({"O": d.Open.values, "H": d.High.values, "L": d.Low.values, "C": d.Close.values, "td": td}, index=t)
    x = x[x.td.dt.dayofweek < 5]
    g = x.groupby("td").agg(O=("O", "first"), H=("H", "max"), L=("L", "min"), C=("C", "last"))
    g["sem"] = g.index - pd.to_timedelta(g.index.dayofweek, unit="D")
    g["dow"] = g.index.dayofweek
    return x, g


def simular(x, td, e, stop, dr, tp):
    b = x[x.td == td]
    for H, L in zip(b.H.values, b.L.values):
        if (L <= stop) if dr == 1 else (H >= stop): return -1.0
        if (H >= tp) if dr == 1 else (L <= tp): return (tp - e) / (e - stop) if dr == 1 else (e - tp) / (stop - e)
    return dr * (b.C.values[-1] - e) / abs(e - stop)


def main(sym):
    d = load(sym)
    x, g = dias(d)
    tr = pd.concat([g.H - g.L, (g.H - g.C.shift()).abs(), (g.L - g.C.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().shift()
    # sesgo diario: cierre de ayer vs media de 20 días; sesgo semanal: cierre de la semana anterior vs media de 4 cierres semanales
    g["sD"] = np.where(g.C > g.C.rolling(20).mean(), 1, -1); g["sD"] = g.sD.shift(1)
    wc = g.groupby("sem").C.last(); sw = pd.Series(np.where(wc > wc.rolling(4).mean(), 1, -1), index=wc.index).shift(1)
    g["sW"] = g["sem"].map(sw)
    semanas = {k: v for k, v in g.groupby("sem")}
    claves = sorted(semanas)
    ext, ops = [], []
    for i, s in enumerate(claves):
        w = semanas[s]
        if not {0, 1, 2, 3}.issubset(set(w.dow)) or i == 0: continue
        prev = semanas[claves[i - 1]]
        sesgo_prev = 1 if prev.C.iloc[-1] > prev.O.iloc[0] else -1
        to = w[w.dow == 1].O.iloc[0]
        for D in (2, 3, 4):
            if D not in set(w.dow): continue
            hoy = w[w.dow == D].iloc[0]; antes = w[w.dow < D]; ayer = w[w.dow == D - 1].iloc[0]
            dr = 1 if hoy.O > to else -1
            hi, lo = antes.H.max(), antes.L.min()
            a_favor = (hoy.H > hi) if dr == 1 else (hoy.L < lo)
            contra = (hoy.L < lo) if dr == 1 else (hoy.H > hi)
            ext.append(dict(dia=NOMBRE[D], a_favor=a_favor, contra=contra))
            e = hoy.O; sp = spread(sym, e); a = atr.get(hoy.name, np.nan)
            if np.isnan(a): continue
            stop = (ayer.L - sp - 0.1 * a) if dr == 1 else (ayer.H + sp + 0.1 * a)
            risk = abs(e - stop)
            if dr * (e - stop) <= 0 or risk <= 3 * sp: continue
            for obj in ("2R", "extremo semana"):
                tp = e + dr * 2 * risk if obj == "2R" else (hi if dr == 1 else lo)
                if dr * (tp - e) <= sp: continue
                r = simular(x, hoy.name, e, stop, dr, tp) - sp / risk
                ops.append(dict(dia=NOMBRE[D], obj=obj, R=r, sesgo=dr == sesgo_prev, W=dr == hoy.sW, Dd=dr == hoy.sD, mitad=1 if hoy.name < SPLIT else 2,
                                lado="compra" if dr == 1 else "venta", fecha=str(hoy.name.date())))
    e = pd.DataFrame(ext)
    res = {"extremos": {dn: dict(semanas=int((e.dia == dn).sum()),
                                 pasa_extremo_a_favor_pct=round(100 * float(e[e.dia == dn].a_favor.mean()), 1),
                                 pasa_extremo_contrario_pct=round(100 * float(e[e.dia == dn].contra.mean()), 1))
                        for dn in NOMBRE.values()}, "operaciones": {}}
    for dn in NOMBRE.values():
        for obj in ("2R", "extremo semana"):
            for f, fn in (("todas", lambda z: True), ("+sesgo semana anterior", lambda z: z["sesgo"]),
                          ("+W", lambda z: z["W"]), ("+D", lambda z: z["Dd"]), ("+W+D", lambda z: z["W"] and z["Dd"]),
                          ("contra W y D", lambda z: not z["W"] and not z["Dd"]),
                          ("compra", lambda z: z["lado"] == "compra"), ("venta", lambda z: z["lado"] == "venta"),
                          ("compra +W+D", lambda z: z["lado"] == "compra" and z["W"] and z["Dd"]),
                          ("venta +W+D", lambda z: z["lado"] == "venta" and z["W"] and z["Dd"])):
                res["operaciones"][f"{dn} | {obj} | {f}"] = st([z for z in ops if z["dia"] == dn and z["obj"] == obj and fn(z)])
    return res


def st(z):
    if len(z) < 10: return dict(n=len(z))
    r = np.array([x["R"] for x in z]); h = np.array([x["mitad"] for x in z])
    eq = pk = 1.0; dd = 0.0
    for v in r: eq *= 1 + 0.0075 * v; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                gana=round(float((r > 0).mean()), 2), mitad1=round(float(r[h == 1].mean()), 3),
                mitad2=round(float(r[h == 2].mean()), 3), caida_pct=round(100 * dd, 1))


if __name__ == "__main__":
    todo = {}
    for s in MERCADOS:
        todo[s] = r = main(s)
        print(s, r["extremos"])
        for k, v in r["operaciones"].items(): print("   ", k.ljust(45), v)
    json.dump(todo, open("results/jueves.json", "w"), indent=1, ensure_ascii=False)
