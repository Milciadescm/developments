"""Quarterly Theory / secuencia de cuartos (12 dic 2026). Hipotético. Implementación propia.

Idea (referencia del usuario: "Quarterly Theory, Quarter sequence"): cada ciclo de tiempo se divide en 4 cuartos
Q1 acumulación, Q2 manipulación, Q3 distribución, Q4 continuación/reversa. "True open" = apertura de Q2.
Escalas medidas (hora NY):
  semana : Q1 lunes, Q2 martes, Q3 miércoles, Q4 jueves (días de trading de 18:00 a 18:00); viernes fuera.
  día    : Q1 18-00, Q2 00-06, Q3 06-12, Q4 12-18.
  sesión : cada bloque de 6 h del día dividido en 4 de 90 min.
Preguntas:
  1. ¿En qué cuarto se hace el extremo CONTRARIO a la dirección del ciclo (la "manipulación") y el extremo A FAVOR?
     Dirección = cierre de Q4 vs true open.
  2. ¿El precio vuelve al true open en Q3/Q4 si Q3 empieza lejos de él?
Control: los mismos 4 cuartos de cada ciclo en orden al azar (cada cuarto conserva su recorrido interno), 5 veces.
Si el orden Q1->Q2->Q3->Q4 importa, el real se aparta del barajado.
Operación probada (día): al empezar Q3 (06:00 NY), si Q2 tomó un solo lado del rango de Q1:
  "reversa" = operar en contra de lo que barrió Q2 (lo que dice la teoría), stop más allá del extremo de Q2, 2R, cierre 18:00.
  "continuación" = a favor de lo que barrió Q2, stop en el true open... (aquí: stop al otro lado del rango de Q1), 2R, cierre 18:00.
    python -m fibfvg.cuartos -> results/cuartos.json
"""
import json

import numpy as np
import pandas as pd

from .smt import load, spread

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz=NY)
MERCADOS = ["XAUUSD", "XAGUSD", "NAS100", "US500", "BTCUSDT", "ETHUSDT"]


def ciclos(d, escala):
    """Lista de ciclos: cada uno = lista de 4 arrays (O, H, L, C) M15 por cuarto + fecha."""
    t = d.index
    out = []
    if escala == "dia":
        key = (t + pd.Timedelta(hours=6)).normalize()                 # ciclo de 18:00 a 18:00
        q = ((t.hour + 6) % 24) // 6
    elif escala == "sesion":
        base = (t + pd.Timedelta(hours=6))
        key = base.floor("6h")
        q = ((base.hour % 6) * 60 + base.minute) // 90
    else:                                                             # semana
        dia = (t + pd.Timedelta(hours=6)).normalize()
        key = dia - pd.to_timedelta(dia.dayofweek, unit="D")
        q = dia.dayofweek                                             # 0 lun ... 3 jue, 4 vie
    df = pd.DataFrame({"O": d.Open.values, "H": d.High.values, "L": d.Low.values, "C": d.Close.values,
                       "k": key, "q": np.asarray(q)}, index=t)
    for k, g in df.groupby("k"):
        partes = [g[g.q == i] for i in range(4)]
        n = [len(p) for p in partes]
        minimo = {"dia": 16, "sesion": 4, "semana": 60}[escala]
        if min(n) < minimo: continue
        out.append((k, [(p.O.values, p.H.values, p.L.values, p.C.values) for p in partes]))
    return out


def metricas(cs):
    """cs: lista de 4 (O,H,L,C). Devuelve cuarto del extremo contrario, del extremo a favor, y regreso al true open."""
    to = cs[1][0][0]                                                  # true open = apertura de Q2
    H = [c[1].max() for c in cs]; L = [c[2].min() for c in cs]
    cierre = cs[3][3][-1]
    arriba = cierre > to
    qh, ql = int(np.argmax(H)), int(np.argmin(L))
    contra, favor = (ql, qh) if arriba else (qh, ql)
    o3 = cs[2][0][0]
    lejos = abs(o3 - to)
    vuelve = (min(L[2], L[3]) <= to <= max(H[2], H[3])) if lejos > 0 else True
    return contra, favor, vuelve


def barajar(cs, rng):
    """Reordena los 4 cuartos al azar conservando el recorrido interno de cada uno (relativo a su apertura)."""
    orden = rng.permutation(4)
    nuevo, px = [], cs[0][0][0]
    for i in orden:
        O, H, L, C = cs[i]; o0 = O[0]
        nuevo.append((O - o0 + px, H - o0 + px, L - o0 + px, C - o0 + px))
        px = C[-1] - o0 + px
    return nuevo


def operar(sym, cyc):
    """Escala día: a las 06:00 (inicio de Q3), si Q2 tomó un solo lado del rango de Q1."""
    res = []
    for k, cs in cyc:
        q1h, q1l = cs[0][1].max(), cs[0][2].min()
        q2h, q2l = cs[1][1].max(), cs[1][2].min()
        arriba, abajo = q2h > q1h, q2l < q1l
        if arriba == abajo: continue
        e = cs[2][0][0]; sp = spread(sym, e)
        H = np.concatenate([cs[2][1], cs[3][1]]); L = np.concatenate([cs[2][2], cs[3][2]]); C = np.concatenate([cs[2][3], cs[3][3]])
        for modo in ("reversa", "continuacion"):
            if modo == "reversa":
                dr = -1 if arriba else 1
                stop = (q2h if arriba else q2l) + (sp if dr == -1 else -sp)
            else:
                dr = 1 if arriba else -1
                stop = (q1l if arriba else q1h) - dr * sp
            risk = abs(e - stop)
            if dr * (e - stop) <= 0 or risk <= 3 * sp: continue
            tp = e + dr * 2 * risk; r = None
            for j in range(len(H)):
                if (L[j] <= stop) if dr == 1 else (H[j] >= stop): r = -1.0; break
                if (H[j] >= tp) if dr == 1 else (L[j] <= tp): r = 2.0; break
            if r is None: r = dr * (C[-1] - e) / risk
            res.append(dict(modo=modo, R=r - sp / risk, mitad=1 if k < SPLIT.tz_localize(None) else 2))
    return res


def iman(sym, cyc, min_frac=0.25):
    """A las 06:00 (inicio de Q3): si el precio está lejos del true open (>= min_frac del rango de Q1+Q2), operar hacia él.
    Objetivo = true open; stop = misma distancia del otro lado (1:1); cierre 18:00. Costo: spread."""
    res = []
    for k, cs in cyc:
        to = cs[1][0][0]; e = cs[2][0][0]
        rng_ = max(cs[0][1].max(), cs[1][1].max()) - min(cs[0][2].min(), cs[1][2].min())
        dist = abs(e - to); sp = spread(sym, e)
        if rng_ <= 0 or dist < min_frac * rng_ or dist <= 4 * sp: continue
        dr = 1 if to > e else -1; stop = e - dr * dist
        H = np.concatenate([cs[2][1], cs[3][1]]); L = np.concatenate([cs[2][2], cs[3][2]]); C = np.concatenate([cs[2][3], cs[3][3]])
        r = None
        for j in range(len(H)):
            if (L[j] <= stop) if dr == 1 else (H[j] >= stop): r = -1.0; break
            if (H[j] >= to) if dr == 1 else (L[j] <= to): r = 1.0; break
        if r is None: r = dr * (C[-1] - e) / dist
        res.append(dict(R=r - sp / dist, mitad=1 if k < SPLIT.tz_localize(None) else 2, lado="compra" if dr == 1 else "venta"))
    return res


def st(z):
    if len(z) < 10: return dict(n=len(z))
    r = np.array([x["R"] for x in z]); h = np.array([x["mitad"] for x in z])
    eq = pk = 1.0; dd = 0.0
    for v in r: eq *= 1 + 0.0075 * v; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                mitad1=round(float(r[h == 1].mean()), 3), mitad2=round(float(r[h == 2].mean()), 3), caida_pct=round(100 * dd, 1))


def main(sym, rng):
    d = load(sym)
    d.index = d.index.tz_localize(None)
    out = {}
    for escala in ("semana", "dia", "sesion"):
        cyc = ciclos(d, escala)
        real = np.array([metricas(cs) for _, cs in cyc])
        ctrl = np.array([metricas(barajar(cs, rng)) for _, cs in cyc for _ in range(5)])
        dist = lambda a, col: [round(100 * float((a[:, col] == i).mean()), 1) for i in range(4)]
        out[escala] = dict(ciclos=len(cyc),
                           extremo_contrario_Q1_Q4_pct=dist(real, 0), azar_contrario=dist(ctrl, 0),
                           extremo_a_favor_Q1_Q4_pct=dist(real, 1), azar_a_favor=dist(ctrl, 1),
                           vuelve_al_true_open_pct=round(100 * float(real[:, 2].mean()), 1),
                           azar_vuelve=round(100 * float(ctrl[:, 2].mean()), 1))
        if escala == "dia":
            ops = operar(sym, cyc)
            out["operacion_dia"] = {m: st([x for x in ops if x["modo"] == m]) for m in ("reversa", "continuacion")}
            im = iman(sym, cyc)
            out["iman_true_open"] = {"todas": st(im), "compra": st([x for x in im if x["lado"] == "compra"]),
                                     "venta": st([x for x in im if x["lado"] == "venta"])}
    return out


if __name__ == "__main__":
    rng = np.random.default_rng(5)
    todo = {}
    for s in MERCADOS:
        todo[s] = r = main(s, rng)
        print(s)
        for esc in ("semana", "dia", "sesion"):
            v = r[esc]
            print(f"  {esc:7s} n={v['ciclos']:5d} contrario {v['extremo_contrario_Q1_Q4_pct']} azar {v['azar_contrario']} | "
                  f"a favor {v['extremo_a_favor_Q1_Q4_pct']} azar {v['azar_a_favor']} | true open {v['vuelve_al_true_open_pct']} azar {v['azar_vuelve']}")
        print("  operacion", r["operacion_dia"])
        print("  iman true open", r["iman_true_open"])
    json.dump(todo, open("results/cuartos.json", "w"), indent=1, ensure_ascii=False)
