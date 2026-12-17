"""¿Cómo y cuándo cierra el Setup B (4 horas) del bot de fondeo, y le falta un objetivo? 15 dic 2026. Hipotético.

Mismo setup que fibfvg/fractal24.engine (H4, stop en el origen del impulso, orden límite en 0.705 válida 24 h), pero cada
operación se sigue vela a vela en H1 desde que se llena hasta 24 h después o el viernes 16:00 NY.
Mercados de fondeo: BTCUSD, US500, NAS100 (y oro/plata solo como referencia).
Salidas comparadas (todas cierran como máximo a las 24 h o el viernes 16:00 NY):
  tiempo (la actual) | TP 0.5/1/1.5/2/3R | breakeven al llegar a +1R | TP 2R + breakeven en 1R | 50 % en 1R y el resto por tiempo |
  persecución (stop a MFE - 1R después de +1R) | tiempo 12 h / 16 h / 20 h.
Dentro de cada vela H1 el stop se revisa primero (conservador). Costos: un spread y swap si pasa la noche (fibfvg/swaps.RATE).
Reporta: R real, t, mitades (2025-08-19), aciertos, pips (stop, resultado, MFE), R de 100 pips (regla del 15 dic), hora NY de entrada
y de salida, y en qué terminó cada operación.
    python -m fibfvg.prop24_salidas -> results/prop24_salidas.json
"""
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .engines import atr, htf_bias
from .fractal24 import bars, SPLIT
from .intraday24 import friday_close
from .levels import load_sym
from .pips import PIP
from .swaps import RATE

NY = "America/New_York"
PROP = ["BTCUSD", "US500", "NAS100"]


def caminos(sym, daily, h1, L=20):
    spec = SYMBOLS[sym]; b = bars(h1, "H4")
    hb = htf_bias(daily)
    bias = pd.DataFrame(dict(w=hb.w.values, m=hb.m.values), index=hb.index.normalize())
    bb = bias.reindex(b.index.normalize(), method="ffill").fillna(0)
    ok_dir = np.where((bb.w.values == bb.m.values), bb.w.values, 0)
    A = atr(b, 20).values; T = b.index; life = pd.Timedelta(hours=24)
    H1 = h1; t1 = H1.index
    out = []
    for d in (1, -1):
        O, H, Lo, C = (b.Open.values, b.High.values, b.Low.values, b.Close.values)
        o, h, l, c = (O, H, Lo, C) if d == 1 else (-O, -Lo, -H, -C)
        ho, hh, hl, hc = (H1.Open.values, H1.High.values, H1.Low.values, H1.Close.values)
        if d == -1: ho, hh, hl, hc = -ho, -hl, -hh, -hc
        setup = None; busy = T[0]
        for i in range(L + 2, len(c)):
            if setup is not None and T[i] >= busy:
                if T[i] - setup["t"] > life or o[i] <= setup["stop"]:
                    setup = None
                elif l[i] <= setup["entry"]:
                    e = min(o[i], setup["entry"]); s = setup["stop"]; r = e - s; st = setup; setup = None
                    if r <= 3 * spec.spread: continue
                    t0 = T[i]; fin = min(t0 + life, friday_close(t0))
                    a, z = t1.searchsorted(t0), t1.searchsorted(fin)
                    # la vela H4 del llenado: solo cuenta el stop (como fractal24)
                    stop_en_llenado = l[i] <= s
                    seg = slice(t1.searchsorted(t0 + pd.Timedelta(hours=4)), z)
                    cam = dict(sym=sym, d=d, t0=t0, fin=fin, e=e, r=r, stop_llenado=bool(stop_en_llenado),
                               hi=(hh[seg] - e) / r, lo=(hl[seg] - e) / r, cl=(hc[seg] - e) / r, op=(ho[seg] - e) / r, tt=t1[seg],
                               ext=(st["ext"] - e) / r, sp=spec.spread / r, swap=abs(e) * RATE[sym] / 365 / r, mitad=1 if t0 < SPLIT else 2)
                    out.append(cam)
                    busy = fin
                    continue
            if ok_dir[i] != d or np.isnan(A[i - 1]) or T[i] < busy:
                continue
            if h[i] >= h[i - L:i].max():
                seg = l[i - L + 1:i + 1]; j0 = i - L + 1 + int(np.argmin(seg))
                lo, hi = seg.min(), h[i]; rng = hi - lo
                if rng < 1.5 * A[i - 1] or not any(l[j] > h[j - 2] for j in range(max(j0 + 2, 2), i + 1)):
                    continue
                setup = dict(entry=hi - 0.705 * rng, stop=lo, ext=hi, t=T[i])
    return out


def salir(c, regla):
    """devuelve (R bruto, motivo, hora de salida)."""
    if c["stop_llenado"]: return -1.0, "stop", c["t0"]
    hi, lo, cl, op, tt = c["hi"], c["lo"], c["cl"], c["op"], c["tt"]
    if not len(cl): return 0.0, "tiempo", c["t0"]
    tp = regla.get("tp"); be = regla.get("be"); horas = regla.get("horas", 24); medio = regla.get("medio"); pers = regla.get("pers")
    stop = -1.0; mfe = 0.0; parcial = None
    limite = c["t0"] + pd.Timedelta(hours=horas)
    for q in range(len(cl)):
        if tt[q] >= limite:
            q0 = max(q - 1, 0); R = cl[q0]
            return (R if parcial is None else 0.5 * parcial + 0.5 * R), "tiempo", tt[q0]
        if lo[q] <= stop:
            x = min(op[q], stop) if q > 0 else stop
            return (x if parcial is None else 0.5 * parcial + 0.5 * x), ("stop" if stop < 0 else "breakeven/persecución"), tt[q]
        if medio and parcial is None and hi[q] >= 1:
            parcial = 1.0
        if tp is not None and hi[q] >= tp:
            x = max(op[q], tp)
            return (x if parcial is None else 0.5 * parcial + 0.5 * x), "objetivo", tt[q]
        mfe = max(mfe, hi[q])
        if be is not None and mfe >= be: stop = max(stop, 0.0)
        if pers and mfe >= 1: stop = max(stop, mfe - 1)
    R = cl[-1]
    return (R if parcial is None else 0.5 * parcial + 0.5 * R), "tiempo", tt[-1]


REGLAS = {
    "tiempo 24 h (actual)": {}, "TP 0.5R": {"tp": 0.5}, "TP 1R": {"tp": 1}, "TP 1.5R": {"tp": 1.5}, "TP 2R": {"tp": 2}, "TP 3R": {"tp": 3},
    "TP en el extremo del impulso": {"tp": "ext"}, "breakeven en +1R": {"be": 1}, "TP 2R + breakeven en 1R": {"tp": 2, "be": 1},
    "50 % en 1R + resto por tiempo": {"medio": True}, "persecución (MFE-1R)": {"pers": True},
    "tiempo 12 h": {"horas": 12}, "tiempo 16 h": {"horas": 16}, "tiempo 20 h": {"horas": 20},
}


def main():
    data = {s: load_sym(s) for s in SYMBOLS}
    cams = [x for s, (d, h) in data.items() for x in caminos(s, d, h)]
    out = dict(nota="hipotético; setup B (4 h) del bot de fondeo; caminos en H1; stop primero dentro de la vela")
    # 1) cómo terminan hoy: motivo, horas, MFE, pips
    out["actual"] = {}
    print("== cómo terminan hoy (tiempo 24 h)")
    for sym in PROP + ["XAUUSD", "XAGUSD"]:
        g = [c for c in cams if c["sym"] == sym]
        if not g: continue
        res = [salir(c, {}) for c in g]
        R = np.array([x[0] - c["sp"] - (c["swap"] if x[2].normalize() > c["t0"].normalize() else 0) for x, c in zip(res, g)])
        mfe = np.array([max(0.0, c["hi"].max()) if len(c["hi"]) and not c["stop_llenado"] else 0.0 for c in g])
        pip = PIP[sym]
        motivos = pd.Series([x[1] for x in res]).value_counts().to_dict()
        hora_ent = pd.Series([c["t0"].tz_convert(NY).hour for c in g]).value_counts().sort_index().to_dict()
        hora_sal = pd.Series([x[2].tz_convert(NY).hour for x in res]).value_counts().sort_index().to_dict()
        dur = np.array([(x[2] - c["t0"]).total_seconds() / 3600 + 1 for x, c in zip(res, g)])
        f = dict(n=len(g), por_mes=round(len(g) / 34.5, 1), R=round(float(R.mean()), 3), t=round(float(R.mean() / R.std(ddof=1) * np.sqrt(len(R))), 2),
                 aciertos_pct=round(float((R > 0).mean() * 100)), motivos=motivos,
                 horas_mediana=round(float(np.median(dur)), 1), stop_pips=round(float(np.median([c["r"] / pip for c in g]))),
                 resultado_pips=round(float(np.mean(R * np.array([c["r"] for c in g]) / pip))),
                 R100=round(float(np.mean(R * np.array([c["r"] for c in g]) / pip)) / 100, 2),
                 mfe_R_mediana=round(float(np.median(mfe)), 2), mfe_pips_mediana=round(float(np.median(mfe * np.array([c["r"] for c in g]) / pip))),
                 llega_1R_pct=round(float((mfe >= 1).mean() * 100)), llega_2R_pct=round(float((mfe >= 2).mean() * 100)),
                 llega_3R_pct=round(float((mfe >= 3).mean() * 100)),
                 R_al_cierre_de_los_que_llegaron_a_1R=round(float(R[mfe >= 1].mean()), 2) if (mfe >= 1).any() else None,
                 hora_entrada_NY=hora_ent, hora_salida_NY=hora_sal)
        out["actual"][sym] = f; print(" ", sym, {k: v for k, v in f.items() if k not in ("hora_entrada_NY", "hora_salida_NY")})
    # 2) salidas comparadas, solo mercados de fondeo
    out["salidas"] = {}
    print("\n== salidas comparadas (BTC + US500 + NAS100)")
    g = [c for c in cams if c["sym"] in PROP]
    for nom, regla in REGLAS.items():
        Rs = []
        for c in g:
            rg = dict(regla)
            if rg.get("tp") == "ext": rg["tp"] = c["ext"]
            x = salir(c, rg)
            Rs.append(x[0] - c["sp"] - (c["swap"] if x[2].normalize() > c["t0"].normalize() else 0))
        R = np.array(Rs); m = np.array([c["mitad"] for c in g])
        fila = dict(n=len(R), R=round(float(R.mean()), 3), t=round(float(R.mean() / R.std(ddof=1) * np.sqrt(len(R))), 2),
                    mitad1=round(float(R[m == 1].mean()), 3), mitad2=round(float(R[m == 2].mean()), 3), aciertos_pct=round(float((R > 0).mean() * 100)),
                    por_mercado={s: round(float(R[[c["sym"] == s for c in g]].mean()), 3) for s in PROP})
        out["salidas"][nom] = fila
        print(f"  {nom:32s} R {fila['R']:+.3f} t {fila['t']:+.2f} m1 {fila['mitad1']:+.3f} m2 {fila['mitad2']:+.3f} ac {fila['aciertos_pct']}% {fila['por_mercado']}")
    json.dump(out, open("results/prop24_salidas.json", "w"), indent=1, default=str, ensure_ascii=False)


if __name__ == "__main__":
    main()
